"""计算结果 ORM 模型（P5-3 计算引擎持久化）。

含 8 类 Result 表（FlashResult / PsvResult / VesselResult / Cv / CoolingTower /
Psychro / OpenChannel / Filtration）+ 4 类反应/平衡支撑表（ConstCpResult 等）。
所有表继承 TaggedRecordMixin（强制 tag_number NOT NULL）。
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
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import (
    CheckResult,
    DesignStage,
    FlowPattern,
    PipeType,
    PumpOperation,
    ReliefScenario,
    TwoPhaseCheck,
)
from app.db.base import Base
from app.models.mixins import RecordMixin, TaggedRecordMixin


class FlashResult(TaggedRecordMixin, Base):
    """闪蒸计算结果（flash_results 表，继承 TaggedRecordMixin 强制 tag_number）。

    业务：T/P/PT_FLASH 三类闪蒸结果；input_json/output_json JSONB 双容器
    （输入条件 + 输出物性/组成）；stream_id 索引关联源 stream。
    """

    __tablename__ = "flash_results"
    flash_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    stream_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("streams.stream_id"), index=True)
    calc_type: Mapped[str] = mapped_column(String(30))
    method: Mapped[str] = mapped_column(String(20))
    input_json: Mapped[dict] = mapped_column(JSONB)
    output_json: Mapped[dict] = mapped_column(JSONB)


class PipingResult(RecordMixin, Base):
    """管道记录（字典表16）。line_no 位号唯一含 OBSOLETE。"""

    __tablename__ = "piping_results"
    __table_args__ = (
        # unique constraint (project_id, line_no) is set via naming convention on declared_attr
    )
    pipe_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    seq_no: Mapped[int] = mapped_column(comment="一览表序号")
    line_no: Mapped[str] = mapped_column(String(50), unique=False)
    line_size: Mapped[str] = mapped_column(String(20))
    material_class: Mapped[str] = mapped_column(
        String(20), ForeignKey("pipe_classes.class_id"), comment="材料等级"
    )
    fluid_code: Mapped[str] = mapped_column(String(10))
    fluid_name: Mapped[str] = mapped_column(String(100))
    fluid_phase: Mapped[str] = mapped_column(String(20))
    fluid_category: Mapped[str] = mapped_column(String(10), comment="D/M/NORMAL")
    toxic_class: Mapped[str | None] = mapped_column(String(30))
    pipe_grade: Mapped[str | None] = mapped_column(String(30))
    insulation_code: Mapped[str | None] = mapped_column(String(20))
    insulation_thickness: Mapped[float | None] = mapped_column(Float, comment="mm")
    paint_code: Mapped[str | None] = mapped_column(String(20))
    tracing_type: Mapped[str | None] = mapped_column(String(10), comment="J/T/TE/NONE")
    holding_temp: Mapped[float | None] = mapped_column(Float, comment="°C")
    source_pid: Mapped[str] = mapped_column(String(50), comment="P&ID 引用")
    line_from: Mapped[str] = mapped_column(String(100))
    line_to: Mapped[str] = mapped_column(String(100))
    norm_oper_press: Mapped[float] = mapped_column(Float, comment="MPaG")
    max_oper_press: Mapped[float] = mapped_column(Float)
    norm_oper_temp: Mapped[float] = mapped_column(Float, comment="°C")
    max_oper_temp: Mapped[float] = mapped_column(Float)
    alt_norm_oper_press: Mapped[float | None] = mapped_column(Float)
    alt_max_oper_press: Mapped[float | None] = mapped_column(Float)
    alt_norm_oper_temp: Mapped[float | None] = mapped_column(Float)
    alt_max_oper_temp: Mapped[float | None] = mapped_column(Float)
    design_press: Mapped[float] = mapped_column(Float, comment="MPaG")
    design_vacuum: Mapped[float | None] = mapped_column(Float)
    design_temp: Mapped[float] = mapped_column(Float)
    design_min_temp: Mapped[float | None] = mapped_column(Float)
    piping_category: Mapped[str] = mapped_column(String(10), comment="GC1/GC2/GC3")
    pressure_test_medium: Mapped[str] = mapped_column(String(10), comment="WATER/AIR")
    pressure_test_press: Mapped[float] = mapped_column(Float)
    ndt_method: Mapped[str | None] = mapped_column(String(10), comment="RT/UT/MT/PT/NONE")
    ndt_ratio: Mapped[float | None] = mapped_column(Float, comment="%")
    ndt_tech_level: Mapped[str | None] = mapped_column(String(10))
    leak_test_medium: Mapped[str | None] = mapped_column(String(10), comment="AIR/WATER")
    leak_test_press: Mapped[float | None] = mapped_column(Float)
    check_class: Mapped[str] = mapped_column(String(5), comment="I~V")
    cleaning_method: Mapped[list | None] = mapped_column(JSONB, comment="PI/PA/DG/SO 多选")
    stress_analysis_level: Mapped[str | None] = mapped_column(String(10))
    remark: Mapped[str | None] = mapped_column(String(500))
    # P4-0-2 SUP-008 OPEN-008 字段（11 列）
    line_description: Mapped[str | None] = mapped_column(String(200))
    pipe_type: Mapped[PipeType | None] = mapped_column(
        Enum(PipeType, name="pipe_type_enum", native_enum=True)
    )
    max_flow_factor: Mapped[float | None] = mapped_column(Float)
    selected_diameter: Mapped[float | None] = mapped_column(Float, comment="mm")
    liquid_velocity_max: Mapped[float | None] = mapped_column(Float, comment="m/s")
    gas_velocity_max: Mapped[float | None] = mapped_column(Float, comment="m/s")
    pressure_drop_per_100m: Mapped[float | None] = mapped_column(
        Float, comment="kPa/100m"
    )
    selected_pipe_size: Mapped[str | None] = mapped_column(String(20))
    recommended_pipe_size: Mapped[str | None] = mapped_column(String(20))
    check_result: Mapped[CheckResult | None] = mapped_column(
        Enum(CheckResult, name="check_result_enum", native_enum=True)
    )
    velocity_range_reference: Mapped[str | None] = mapped_column(String(100))


class PipeNetworkResult(TaggedRecordMixin, Base):
    """管网压降计算结果（pipe_network_results 表，继承 TaggedRecordMixin）。

    业务：管道网络图节点/边的逐段压降计算结果；output_json 承载每段管径+流速
    +压降+汇合点压力；tag_number 关联位号（与 stream/pipe 同项目内唯一）。
    """

    __tablename__ = "pipe_network_results"
    network_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    input_json: Mapped[dict] = mapped_column(JSONB)
    output_json: Mapped[dict] = mapped_column(JSONB)


class PumpResult(TaggedRecordMixin, Base):
    """泵选型/校核结果（pump_results 表，tag_number 位号 P-xxx 唯一）。

    业务：单级/多级离心泵流量扬程+效率+轴功率+NPSHa；input_params/output_params
    JSONB 双容器；API 610 type（OH1/OH2/BB1/BB3/VS1 等）锁定驱动校验。
    """

    __tablename__ = "pump_results"
    pump_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    basic_info_json: Mapped[dict] = mapped_column(JSONB)
    fluid_properties_json: Mapped[dict] = mapped_column(JSONB)
    flow_rates_json: Mapped[dict] = mapped_column(JSONB)
    suction_calculation_json: Mapped[dict] = mapped_column(JSONB)
    discharge_calculation_json: Mapped[dict] = mapped_column(JSONB)
    differential_pressure_json: Mapped[dict] = mapped_column(JSONB)
    design_pressure_json: Mapped[dict] = mapped_column(JSONB)
    power_consumption_json: Mapped[dict] = mapped_column(JSONB)
    control_valve_json: Mapped[dict | None] = mapped_column(JSONB)
    equivalent_length_json: Mapped[dict | None] = mapped_column(JSONB)
    pressure_drop_details_json: Mapped[dict | None] = mapped_column(JSONB)
    line_references_json: Mapped[dict | None] = mapped_column(JSONB)
    actual_head: Mapped[float | None] = mapped_column(Float)
    actual_efficiency: Mapped[float | None] = mapped_column(Float)
    actual_motor_power: Mapped[float | None] = mapped_column(Float)
    actual_npshr: Mapped[float | None] = mapped_column(Float)
    vendor_model: Mapped[str | None] = mapped_column(String(100))
    actual_data_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    # P4-0-2 SUP-008 OPEN-008/009 字段（5 列：4 选型 + design_stage）
    selected_pump_model: Mapped[str | None] = mapped_column(String(100))
    selected_motor_model: Mapped[str | None] = mapped_column(String(100))
    selected_motor_power: Mapped[float | None] = mapped_column(Float, comment="kW")
    pump_operation: Mapped[PumpOperation | None] = mapped_column(
        Enum(PumpOperation, name="pump_operation_enum", native_enum=True)
    )
    design_stage: Mapped[DesignStage] = mapped_column(
        Enum(DesignStage, name="design_stage_enum", native_enum=True),
        nullable=False,
        default=DesignStage.BASIC,
        comment="设计阶段 BASIC/DETAIL（OPEN-009）",
    )
    # P4-4-4 PUMP 链：链完整入出参 JSON（与 PIPE/PIPE_NET 同语义）
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="PUMP 链入参（P4-4-4）")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="PUMP 链出参（P4-4-4）")
    # 批 4b（TODO-026）：PCS-DICT-007-SUP-006 §2.1 数据表子结构（客户端透传容器）
    data_sheet_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="PCS-DICT-007-SUP-006 §2.1 turbine_data_sheet_json（客户端透传）",
    )


class PsvResult(TaggedRecordMixin, Base):
    """PSV 安全阀选型/校核结果（psv_results 表，V1.14 扩展 19 列）。

    业务：PSV 计算结果持久化（relief_scenario + sizing 物性 + 阀体选型 15 字段 +
    orifice 候选 + warnings JSON）；OPEN-10 V1.14 加 valve_type/body_material/
    bellows_material/flange_class/back_pressure_* + kb_factor/cdtp_applied 等。
    """

    __tablename__ = "psv_results"
    psv_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    set_pressure: Mapped[float] = mapped_column(Float)
    relief_capacity: Mapped[float] = mapped_column(Float)
    orifice_area: Mapped[float] = mapped_column(Float)
    blowdown: Mapped[float] = mapped_column(Float)
    orifice_designation: Mapped[str] = mapped_column(String(20))
    inlet_size: Mapped[str] = mapped_column(String(20))
    outlet_size: Mapped[str] = mapped_column(String(20))
    relief_scenario: Mapped[list] = mapped_column(JSONB, comment="enum[] 多选")
    # P4-0-2 OPEN-009 设计阶段
    design_stage: Mapped[DesignStage] = mapped_column(
        Enum(DesignStage, name="design_stage_enum", native_enum=True),
        nullable=False,
        default=DesignStage.BASIC,
        comment="设计阶段 BASIC/DETAIL（OPEN-009）",
    )
    # P5-0-5 Task 24a：PSV 多标准配置（SUP-P5-PSV-001 §3.2 + ADR-0028 V1.1）
    # standard_profile_code + standard_refs_json 在 P5-3 实施后转 NOT NULL
    standard_profile_code: Mapped[str | None] = mapped_column(
        String(16), comment="API / GB / CUSTOM（来自 project_calculation_standard_profiles）"
    )
    standard_refs_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="各子标准、版本、条款映射（canonical JSON）"
    )
    formula_ref_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="公式溯源（标准/版本/条款，受控词表）"
    )
    pending_review: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("FALSE"),
        comment="标准配置变更后旧记录需复核（G5 门禁）",
    )
    migrated_default: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("FALSE"),
        comment="历史项目迁移默认值（G6 门禁）",
    )
    override_reason: Mapped[str | None] = mapped_column(
        Text, comment="覆盖项目默认标准的理由（G7 门禁）"
    )
    override_approval_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="覆盖审批依据（与 override_reason 成对）"
    )
    # P5-OPEN-10 SUP-P5-PSV-002 V1.14 §3.1 选型 19 字段（净增；inlet/outlet/blowdown 已存在）
    valve_type: Mapped[str | None] = mapped_column(
        String(32), comment="SPRING_LOADED/BALANCED_BELLOWS/PILOT/RUPTURE_DISC（§3.2）"
    )
    body_material: Mapped[str | None] = mapped_column(
        String(32), comment="阀体材料 CARBON_STEEL/SS304/SS316/SS316L/ALLOY（§3.2）"
    )
    bellows_material: Mapped[str | None] = mapped_column(
        String(32), comment="波纹管材料 6 种（§3.8 仅 BALANCED_BELLOWS 必填）"
    )
    flange_class: Mapped[str | None] = mapped_column(
        String(8), comment="150#/300#/600#/900#/1500#/2500#（§3.2）"
    )
    back_pressure_type: Mapped[str | None] = mapped_column(
        String(16), comment="BUILT_UP / SUPERIMPOSED（§3.2）"
    )
    back_pressure_pct: Mapped[float | None] = mapped_column(
        Float, comment="背压百分比 0-50（§3.5）"
    )
    overpressure_pct: Mapped[float | None] = mapped_column(
        Float, comment="超压百分比 10/16/21（API 520 §5.3.1；§3.2）"
    )
    kb_factor: Mapped[float | None] = mapped_column(
        Float, comment="背压修正系数 Kb（§4.3；4 阶段策略）"
    )
    kb_source: Mapped[str | None] = mapped_column(
        String(32), comment="Kb 来源（none/manufacturer:X/api520_fig30/en4126/mixed:X+Y；§4.3）"
    )
    valve_brand: Mapped[str | None] = mapped_column(
        String(32), comment="阀体品牌（自由字符串；V1.14 P2-1 修订；§4.3）"
    )
    cdtp_applied: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("FALSE"),
        comment="CDTP 修正是否生效（SUPERIMPOSED + BP>0；§4.4）",
    )
    orifice_overridden: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("FALSE"),
        comment="用户手动指定 orifice_override（与 orifice_manual 成对；§4.5）",
    )
    orifice_manual: Mapped[str | None] = mapped_column(
        String(8), comment="手动指定孔口字母 D-T（§4.5）"
    )
    rupture_disc_position: Mapped[str | None] = mapped_column(
        String(16), comment="爆破膜位置 UPSTREAM/DOWNSTREAM/NONE（ASME UG-127；§3.2）"
    )
    rupture_disc_kc: Mapped[float | None] = mapped_column(
        Float, comment="爆破膜组合 Kc（UPSTREAM=0.90 / DOWNSTREAM=1.00；ASME UG-127）"
    )
    pilot_temperature_c: Mapped[float | None] = mapped_column(
        Float, comment="先导温度 °C（PILOT_OPERATED 字段；P5 占位）"
    )
    pilot_temp_class: Mapped[str | None] = mapped_column(
        String(16), comment="GENERAL/HIGH_TEMP/CRYOGENIC（PILOT_OPERATED；P5 占位）"
    )
    fire_protection: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("FALSE"),
        comment="防火保护（影响 FIRE 工况计算；§3.2）",
    )
    # P6-OPEN-009 fix（ticket 091500e）：psv_results alembic drift 补 3 列
    # 审计列护栏（calc_lineage §审计列护栏 注释）：stale_resolution_path /
    # hash_changed / changed_fields 只经 calc_lineage.finalize_calc_record
    # 或 CIA 引擎写，业务模块禁止直写；本批次只提供列（业务侧尚未触发审计链）。
    stale_resolution_path: Mapped[str | None] = mapped_column(
        Text, comment="stale 决策链 JSON（业务模块禁直写）"
    )
    hash_changed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("FALSE"),
        comment="record_hash 变更标记（CIA 引擎写；业务模块禁直写）",
    )
    changed_fields: Mapped[dict | None] = mapped_column(
        JSONB, comment="变更字段清单（CIA 引擎写；业务模块禁直写）"
    )
    __table_args__ = (
        CheckConstraint(
            "(override_reason IS NULL AND override_approval_json IS NULL) OR "
            "(override_reason IS NOT NULL AND override_approval_json IS NOT NULL)",
            name="psv_override_paired_chk",
        ),
        CheckConstraint(
            "valve_type IS NULL OR valve_type IN "
            "('SPRING_LOADED', 'BALANCED_BELLOWS', 'PILOT_OPERATED', 'RUPTURE_DISC')",
            name="psv_valve_type_chk",
        ),
        CheckConstraint(
            "NOT cdtp_applied OR back_pressure_type = 'SUPERIMPOSED'",
            name="psv_cdtp_check",
        ),
        CheckConstraint(
            "(NOT orifice_overridden AND orifice_manual IS NULL) OR "
            "(orifice_overridden AND orifice_manual IS NOT NULL)",
            name="psv_orifice_overridden_check",
        ),
        Index(
            "idx_psv_results_pending_review",
            "project_id",
            postgresql_where=text("pending_review = TRUE"),
        ),
        Index(
            "idx_psv_results_migrated_default",
            "project_id",
            postgresql_where=text("migrated_default = TRUE"),
        ),
    )


class FlareSystemResult(TaggedRecordMixin, RecordMixin, Base):
    """FLARE_SYS 火炬系统计算结果（flare_system_results 表，P6-2 Task 18 重构）。

    业务：泄放汇总 / 总管尺寸 / 分液罐尺寸 / 筒体高度 / 辐射校验 / 火炬头选型 /
    扩散浓度 / 噪声预测（后两者完整入参/结果存 input_json/output_json）。
    SPEC §3.2.3 + PCS-DICT-005 §3（radiation_check_json）+ PCS-DICT-007 §第五部分。

    字段双轨：平铺 Float/Boolean 列（report 直接 SELECT）+ JSONB 容器
    （input_json/output_json 业务子结构；radiation_check_json 独立 JSONB 存
    PCS-DICT-005 §3.1 辐射校验完整产物）。
    standard_profile_code 默认 API_521（C-07 锁定 String(16)）。

    RECORD_TYPE_REGISTRY 注册键 = "FlareSystemResult"（P6-2 Task 18）。
    """

    __tablename__ = "flare_system_results"
    flare_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # 溯源
    standard_profile_code: Mapped[str] = mapped_column(
        String(16), nullable=False, default="API_521",
        comment="API_521（SPEC §3.2.3 默认；C-07 String(16) 锁定）",
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False,
        comment="RELIEF_SUMMARY/HEADER_SIZING/KOD_SIZING/STACK_HEIGHT/RADIATION/FLARE_TIP",
    )
    # 结果（平铺字段，SPEC §3.2.3 字段平铺）
    total_relief_load_kg_h: Mapped[float | None] = mapped_column(Float, comment="kg/h")
    header_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="mm")
    header_mach: Mapped[float | None] = mapped_column(Float, comment="马赫数")
    header_pressure_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="kPa")
    kod_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="mm")
    water_seal_height_mm: Mapped[float | None] = mapped_column(Float, comment="mm")
    stack_height_m: Mapped[float | None] = mapped_column(Float, comment="m")
    stack_diameter_m: Mapped[float | None] = mapped_column(Float, comment="m")
    radiation_at_grade_kw_m2: Mapped[float | None] = mapped_column(Float, comment="kW/m²")
    radiation_limit_kw_m2: Mapped[float | None] = mapped_column(Float, comment="kW/m²")
    pass_: Mapped[bool | None] = mapped_column(
        "pass", Boolean, nullable=True, comment="辐射校验 PASS/FAIL（SPEC §3.2.3）",
    )
    flare_tip_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="mm")
    steam_for_smokeless_kg_h: Mapped[float | None] = mapped_column(Float, comment="kg/h")
    # JSONB 容器（PCS-DICT-005 §3.1 辐射校验独立列 + 通用 input/output）
    radiation_check_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="PCS-DICT-005 §3.1 辐射校验完整产物",
    )
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参（业务子结构）")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参（业务子结构）")

    __table_args__ = (
        Index("ix_flare_system_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_flare_system_results_tag_per_project",
        ),
    )


class VesselResult(TaggedRecordMixin, Base):
    """容器（V-）设计/校核结果（vessel_results 表）。

    业务：立式/卧式容器直径+长度+壁厚+封头类型+风载/地震载荷；
    input_json/output_json 双容器，含 TEMA 类型（仅换热器容器相关）。

    P6-4 T2 sizing 6 列（C-08 V1.2 重写）：vmax / csa / nozzle / control /
    residence_time。nullable（不破坏 V1.0 既有 sizing 行）。
    """

    __tablename__ = "vessel_results"
    vessel_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    input_json: Mapped[dict] = mapped_column(JSONB)
    output_json: Mapped[dict] = mapped_column(JSONB)
    # P4-0-2 OPEN-009 设计阶段
    design_stage: Mapped[DesignStage] = mapped_column(
        Enum(DesignStage, name="design_stage_enum", native_enum=True),
        nullable=False,
        default=DesignStage.BASIC,
        comment="设计阶段 BASIC/DETAIL（OPEN-009）",
    )
    # P6-4 T2 C-08 两相分离器尺寸 6 列（V1.2；nullable 兼容 V1.0 既有行）
    vmax_m_s: Mapped[float | None] = mapped_column(
        Float, comment="Souders-Brown Vmax = K × √((ρL − ρV) / ρV) [REF-CA-PR-010 §4.2]",
    )
    csa_min_m2: Mapped[float | None] = mapped_column(
        Float, comment="最小所需气相 CSA = Q_gas / (Vmax × 0.85) [REF-CA-PR-010 §4.3]",
    )
    csa_actual_m2: Mapped[float | None] = mapped_column(
        Float, comment="实际气相 CSA = π·D²/4 [REF-CA-PR-010 §4.3]",
    )
    nozzle_min_id_m: Mapped[float | None] = mapped_column(
        Float, comment="入口喷嘴最小内径 = √(4m²/(π·N·ρ_mix)) [REF-CA-PR-010 §5.1]",
    )
    control_height_m: Mapped[float | None] = mapped_column(
        Float, comment="仪表控制高度 H_c = t_c × Q / (3600·CSA) [REF-CA-PR-010 §5.3]",
    )
    residence_time_s: Mapped[float | None] = mapped_column(
        Float, comment="实际停留时间 V_total / Q_per_vessel_m3_s [REF-CA-PR-010 §5]",
    )
    # 批 4b（TODO-026）：PCS-DICT-007 第二部分 §2.2 数据表子结构（客户端透传容器）
    data_sheet_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="PCS-DICT-007 第二部分 §2.2 vessel_data_sheet_json（客户端透传）",
    )


class ReliefResult(RecordMixin, Base):
    """泄放计算结果（SUP-008 §8.3.2 + P5-OPEN-005，psv_results 选型前置）。

    泄放量计算输入 source_equipment_id（多态：reactor/vessel/heat exchanger），
    输出 required_relief_area + selected_psv_id 反查 psv_results。relief_results
    自身不输出设备记录——只承载 API 521 / GB/T 150.1 附录 B 泄放量计算。

    design_stage 不下沉（§8.4 OPEN-009 限 VESSEL/PSV/COLUMN，relief_results 是
    PSV 选型上游，非 COLUMN）；psv_results 已带 design_stage。

    RecordMixin 全套：sign_status/record_hash/approval_* 与其他 16 张计算表一致；
    workspace_id 业务隔离（SUP-008 §8.3.2 未显式列出，按 P5-0-1a 决策 4 加）。
    """

    __tablename__ = "relief_results"
    relief_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    source_equipment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        index=True,
        comment="源设备（多态 FK：reactor/vessel/heat_exchanger，不加 DB 级 FK）",
    )
    relief_scenario: Mapped[ReliefScenario] = mapped_column(
        Enum(ReliefScenario, name="relief_scenario_enum", native_enum=True),
        nullable=False,
        comment="泄放工况（SUP-008 §8.3.2 + P5-OPEN-005 合并 6 态）",
    )
    reactor_volume: Mapped[float | None] = mapped_column(Float, comment="反应器/容器总体积 m³")
    reactor_diameter: Mapped[float | None] = mapped_column(Float, comment="直径 m")
    reactor_height: Mapped[float | None] = mapped_column(Float, comment="高度 m")
    gas_tight_pressure: Mapped[float | None] = mapped_column(Float, comment="气密试验压力 Bar")
    safety_factor: Mapped[float] = mapped_column(
        Float, nullable=False, default=1.2, comment="安全系数（默认 1.2）"
    )
    relief_rate_tier_1: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.7, comment="第一档泄放率 MPa/min（API 521 推荐 0.7）"
    )
    relief_rate_tier_2: Mapped[float] = mapped_column(
        Float, nullable=False, default=1.4, comment="第二档泄放率 MPa/min（API 521 推荐 1.4）"
    )
    relief_rate_tier_3: Mapped[float] = mapped_column(
        Float, nullable=False, default=2.1, comment="第三档泄放率 MPa/min（API 521 推荐 2.1）"
    )
    required_relief_area: Mapped[float | None] = mapped_column(
        Float, comment="所需泄放面积 cm²（API 521 公式输出）"
    )
    selected_psv_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("psv_results.psv_id"),
        comment="选型 PSV（反查 psv_results）；可空：未选型前",
    )
    # P5-0-5 Task 24a：PSV 多标准配置（SUP-P5-PSV-001 §3.2 + ADR-0028 V1.1）
    standard_profile_code: Mapped[str | None] = mapped_column(
        String(16), comment="API / GB / CUSTOM"
    )
    standard_refs_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="各子标准、版本、条款映射"
    )
    formula_ref_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="公式溯源（标准/版本/条款）"
    )
    pending_review: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("FALSE"),
        comment="标准配置变更后旧记录需复核（G5 门禁）",
    )
    migrated_default: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("FALSE"),
        comment="历史项目迁移默认值（G6 门禁）",
    )
    override_reason: Mapped[str | None] = mapped_column(
        Text, comment="覆盖项目默认标准的理由（G7 门禁）"
    )
    override_approval_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="覆盖审批依据"
    )
    __table_args__ = (
        CheckConstraint(
            "(override_reason IS NULL AND override_approval_json IS NULL) OR "
            "(override_reason IS NOT NULL AND override_approval_json IS NOT NULL)",
            name="relief_override_paired_chk",
        ),
        Index(
            "idx_relief_results_pending_review",
            "project_id",
            postgresql_where=text("pending_review = TRUE"),
        ),
        Index(
            "idx_relief_results_migrated_default",
            "project_id",
            postgresql_where=text("migrated_default = TRUE"),
        ),
    )


class ColumnSizingResult(RecordMixin, Base):
    """塔径核算结果（SUP-008 §8.3.3 + P5-OPEN-005，VESSEL/PSV/COLUMN 三表之一）。

    VESSEL/PSV/COLUMN §8.4 OPEN-009：design_stage 列下沉（P5-0-1a 决策）。

    决策说明：
    - RecordMixin 而非 TaggedRecordMixin（SUP-008 §8.3.3 业务位号字段是 column_tag
      非 tag_number；tag_number 留空；service 层强制 (project_id, column_tag) 唯一）
    - 与 vessel_results / psv_results 同构：design_stage(enum, NOT NULL default BASIC)

    **过渡态**（P5-0 批约束 1，2026-09-16 用户裁决 Q2 路径 A）：
    column_tag 列是 P5-0-1a 临时命名。Task 4（P5-0-4 PK rename + flatten）将统一改造为
    tag_number mixin 字段，与 16 张计算表一致。改造方式：
    - alembic: ALTER TABLE column_sizing RENAME COLUMN column_tag TO tag_number
    - ORM: Mapped["column_tag"] → Mapped["tag_number"]（保留 column_tag 业务字段名作为兼容）
    - 影响面：迁移文件 + ORM + 任何引用 column_tag 的 service / test
    """

    __tablename__ = "column_sizing"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_column_sizing_tag",
        ),
    )

    column_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    tag_number: Mapped[str] = mapped_column(String(50), nullable=False)
    column_name: Mapped[str | None] = mapped_column(String(200))
    hysys_flooding_percent: Mapped[float | None] = mapped_column(Float, comment="HYSYS 泛点率 %")
    hysys_calc_diameter_mm: Mapped[float | None] = mapped_column(
        Float, comment="HYSYS 计算塔径 mm"
    )
    selected_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="选取塔径 mm")
    reference_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="参考塔径 mm")
    tray_spacing_mm: Mapped[float | None] = mapped_column(Float, comment="板间距 mm")
    tray_count: Mapped[int | None] = mapped_column(Integer, comment="实际塔板数")
    theoretical_tray_count: Mapped[int | None] = mapped_column(
        Integer, comment="理论塔板数"
    )
    overall_efficiency: Mapped[float | None] = mapped_column(Float, comment="总板效率 %")
    calc_date: Mapped[DateTime | None] = mapped_column(DateTime, comment="计算日期")
    # P5-OPEN-005 §8.4 OPEN-009：VESSEL/PSV/COLUMN 三表 design_stage 下沉
    design_stage: Mapped[DesignStage] = mapped_column(
        Enum(DesignStage, name="design_stage_enum", native_enum=True),
        nullable=False,
        default=DesignStage.BASIC,
        comment="设计阶段 BASIC/DETAIL（§8.4 OPEN-009）",
    )


class MixerResult(RecordMixin, Base):
    """混合器压降结果（SUP-008 §8.3.5 + P5-OPEN-005）。

    混合器（MI-101/MI-201 等）压降核算，2 路组分汇合 + check_result 校核。
    business 字段 mixer_tag 留 RecordMixin tag_number 空（与 column_sizing 同模式）；
    (project_id, mixer_tag) 唯一性由 service 层强制。
    """

    __tablename__ = "mixer_results"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "mixer_tag",
            name="uq_mixer_results_tag",
        ),
    )

    mixer_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    mixer_tag: Mapped[str] = mapped_column(String(50), nullable=False)
    mixer_name: Mapped[str | None] = mapped_column(String(200))
    component_1_name: Mapped[str | None] = mapped_column(String(100), comment="组分 1 名称")
    component_1_flow: Mapped[float | None] = mapped_column(Float, comment="流率 m³/h")
    component_2_name: Mapped[str | None] = mapped_column(String(100), comment="组分 2 名称")
    component_2_flow: Mapped[float | None] = mapped_column(Float, comment="流率 m³/h")
    pressure_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="压降 kPa")
    check_result: Mapped[str | None] = mapped_column(
        String(20), comment="校核 PASS/WARNING/FAIL（与 check_result_enum 同语义字符串）"
    )


class TwoPhaseResult(Base):
    """两相流水力学结果（SUP-008 §8.3.4，P4-0-2 OPEN-008 + P4-TASK0 扩展）。

    P4-0-2 仅含 13 字段；P4-TASK0 补 record_hash 列以接入 calc_lineage 收口
    （RECORD_TYPE_REGISTRY 注册 + finalize_calc_record 可调）。其余门禁列
    （approval / change_* / obsoleted_*）暂不引入，避免破坏 P4-0-2 既有契约。
    """

    __tablename__ = "two_phase_results"
    two_phase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    input_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    output_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    Bx: Mapped[float | None] = mapped_column(Float, comment="Lockhart-Martinelli 参数")
    By: Mapped[float | None] = mapped_column(Float, comment="Lockhart-Martinelli 参数")
    flow_pattern: Mapped[FlowPattern | None] = mapped_column(
        Enum(FlowPattern, name="flow_pattern_enum", native_enum=True)
    )
    two_phase_check: Mapped[TwoPhaseCheck | None] = mapped_column(
        Enum(TwoPhaseCheck, name="two_phase_check_enum", native_enum=True)
    )
    liquid_velocity: Mapped[float | None] = mapped_column(Float, comment="m/s")
    gas_velocity: Mapped[float | None] = mapped_column(Float, comment="m/s")
    pressure_gradient: Mapped[float | None] = mapped_column(Float, comment="kPa/m")
    void_fraction: Mapped[float | None] = mapped_column(Float)
    calc_method: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True))
    # P4-TASK0：接入 calc_lineage 收口
    record_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="",
        comment="SHA-256 截断 16 hex；与 RecordMixin 同语义（P4-TASK0 扩展）",
    )


class SepEquipResult(TaggedRecordMixin, Base):
    """分离设备（旋风/丝网/重力）选型/校核结果（sep_equip_results 表）。

    业务：device_type ∈ {CYCLONE/MIST_ELIMINATOR/GRAVITY_SEPARATOR}；
    input_params/output_params JSONB 容器，含分离效率+压降+尺寸。
    """

    __tablename__ = "sep_equip_results"
    sep_equip_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    input_json: Mapped[dict] = mapped_column(JSONB)
    output_json: Mapped[dict] = mapped_column(JSONB)
    # 批 4b（TODO-026）：PCS-DICT-007 第八部分 数据表子结构（客户端透传容器）
    data_sheet_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="PCS-DICT-007 第八部分 sep_equip_data_sheet_json（客户端透传）",
    )


class HeatResult(TaggedRecordMixin, Base):
    """换热器计算结果（P5-0-2 Task 2 双轨扩展，ADR-0027 V1.0）。

    **双轨结构**：
    - 9 旧标量：equipment_no/equipment_name/**duty**/effective_area/4 压力/u_overall
    - 5 现状 JSONB：air_side/design_conditions/enthalpy_table/input/output
    - 39 新标量 + 3 新 JSONB：详 SUP-009 V1.0 §3.1

    **duty 双轨**（ADR-0027 V1.0 决策 5 跟踪项 — P5-4 已落地）：
    - `duty`（9 旧共享列）：保留向后兼容；新写入同时落双轨
    - `duty_legacy`：P4 上游 duty（即 inp.duty 路径）
    - `duty_calc`：P5 计算 duty（即 htri.heat_duty_w 路径）
    现有 `duty` 默认按溯源未知处理，迁移回填至 `duty_calc`（详 p5_4_heat_duty_split 迁移）。

    PK rename（heat_exchanger_id → heat_calc_id，DICT V3.4 方向）待 Task 4a。
    """
    __tablename__ = "heat_results"
    heat_exchanger_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # 批 7 · TODO-336：无血缘路径（HTRI 无源流 / 重量估算）的 CIA 扫描基线快照
    hash_snapshot: Mapped[str | None] = mapped_column(
        String(64), comment="CIA 扫描基线快照（内容哈希 compute_content_hash；无血缘模块用，TODO-336）"
    )
    exchanger_category: Mapped[str] = mapped_column(String(30), comment="SHELL_TUBE/AIR_COOL/PLATE")
    air_side_json: Mapped[dict | None] = mapped_column(JSONB)
    design_conditions_json: Mapped[dict] = mapped_column(JSONB)
    enthalpy_table_json: Mapped[dict | None] = mapped_column(JSONB)
    input_json: Mapped[dict] = mapped_column(JSONB)
    output_json: Mapped[dict] = mapped_column(JSONB)
    # === 9 旧标量（P5-OPEN-006 保留列，详 ADR-0027 决策 1）===
    equipment_no: Mapped[str | None] = mapped_column(String(30))
    equipment_name: Mapped[str | None] = mapped_column(String(100))
    duty: Mapped[float | None] = mapped_column(Float, comment="9 旧与新轨共享 1 列（向后兼容）")
    # === duty 双轨（ADR-0027 V1.0 决策 5 跟踪项 — P5-4 落地）===
    duty_legacy: Mapped[float | None] = mapped_column(Float, comment="P4 上游 duty")
    duty_calc: Mapped[float | None] = mapped_column(Float, comment="P5 计算 duty")
    effective_area: Mapped[float | None] = mapped_column(Float)
    hot_inlet_pressure: Mapped[float | None] = mapped_column(Float)
    hot_outlet_pressure: Mapped[float | None] = mapped_column(Float)
    cold_inlet_pressure: Mapped[float | None] = mapped_column(Float)
    cold_outlet_pressure: Mapped[float | None] = mapped_column(Float)
    u_overall: Mapped[float | None] = mapped_column(Float)
    # === 39 新标量（SUP-009 §3.1.1-3.1.6，详 ADR-0027 决策 5）===
    # §3.1.1 基础标识 7
    exchanger_type: Mapped[str | None] = mapped_column(String(20), comment="DEU/BEM/AEL/ACHE")
    orientation: Mapped[str | None] = mapped_column(String(20), comment="Horizontal/Vertical")
    units_series: Mapped[int | None] = mapped_column(Integer)
    units_parallel: Mapped[int | None] = mapped_column(Integer)
    shells_per_unit: Mapped[int | None] = mapped_column(Integer)
    total_area_gross: Mapped[float | None] = mapped_column(Float, comment="m²")
    total_area_eff: Mapped[float | None] = mapped_column(Float, comment="m²")
    # §3.1.2 通用热工 8（除 duty 共享 9 旧）
    lmtd: Mapped[float | None] = mapped_column(Float, comment="对数平均温差 °C")
    mtd_corrected: Mapped[float | None] = mapped_column(Float, comment="校正后平均温差 °C")
    emtd: Mapped[float | None] = mapped_column(Float, comment="有效平均温差 °C")
    overdesign_percent: Mapped[float | None] = mapped_column(Float, comment="%")
    u_service: Mapped[float | None] = mapped_column(Float, comment="W/m²·K")
    u_calculated: Mapped[float | None] = mapped_column(Float, comment="W/m²·K")
    u_clean: Mapped[float | None] = mapped_column(Float, comment="W/m²·K")
    heat_exchange_area: Mapped[float | None] = mapped_column(Float, comment="m²")
    # §3.1.4 通用几何 9
    tube_count: Mapped[int | None] = mapped_column(Integer)
    tube_od: Mapped[float | None] = mapped_column(Float, comment="mm")
    tube_id: Mapped[float | None] = mapped_column(Float, comment="mm")
    tube_wall_thickness: Mapped[float | None] = mapped_column(Float, comment="mm")
    tube_length: Mapped[float | None] = mapped_column(Float, comment="m")
    tube_pitch: Mapped[float | None] = mapped_column(Float, comment="mm")
    tube_layout: Mapped[str | None] = mapped_column(String(10), comment="30/45/60/90")
    tube_material: Mapped[str | None] = mapped_column(String(100))
    tube_passes: Mapped[int | None] = mapped_column(Integer)
    # §3.1.4b 管排数（用户 2026-12-12 裁决：**空冷器专属**）
    # ⚠️ 与 `tube_passes`（管程数）是两件事：HTRI 的
    # `Tubepasses/Tuberows | -- | 2 / | 4` 把两者并排写，解析时容易只取
    # 第一个，于是「管程数」悄悄变成「管排数」。
    # ⚠️ **HTRI 导入路径不填**（`htri_parser` 只提 16 个字段），
    # 手工录入（HeatCalcInput）能填。导入的行此列为 NULL。
    tube_rows: Mapped[int | None] = mapped_column(
        Integer, comment="管排数 ACHE 专用")
    # §3.1.4c 壁温（用户 2026-12-12 裁决：**进规格书**）
    # HTRI 的 `Skin temperature, Min/Max` 是一标签两值（空气侧/管程侧
    # 各一对）；本批只取**管程侧**，故两列。
    # ⚠️ 同上，HTRI 导入路径不填。
    skin_temp_min: Mapped[float | None] = mapped_column(Float, comment="°C 管程侧")
    skin_temp_max: Mapped[float | None] = mapped_column(Float, comment="°C 管程侧")
    # === §3.1.4d 主表剩余 4 条缺口（用户 2026-12-12「剩余 5 条补齐」）===
    # 空冷器专属几何：面积比**存 HTRI 原值**而不是自己重算 ——
    # 公式有细微差异时规格书数字会与设计软件对不上，而交付物必须一致。
    extended_area_m2: Mapped[float | None] = mapped_column(Float, comment="m2 ACHE")
    bare_area_m2: Mapped[float | None] = mapped_column(Float, comment="m2 ACHE")
    fan_face_area_ratio: Mapped[float | None] = mapped_column(Float, comment="ACHE")
    # 安全系数是通换热器概念（壳程/管程都有裕度）→ 不限类别
    heat_transfer_safety_factor: Mapped[float | None] = mapped_column(Float)
    # §3.1.5 壳程几何 10
    shell_id: Mapped[float | None] = mapped_column(Float, comment="mm")
    shell_design_pressure: Mapped[float | None] = mapped_column(Float, comment="kPaG")
    shell_design_temp: Mapped[float | None] = mapped_column(Float, comment="°C")
    baffle_type: Mapped[str | None] = mapped_column(
        String(30), comment="PERPEND/SINGLE-SEG/DOUBLE-SEG/NO-TUBES-IN-WINDOW"
    )
    baffle_cut_percent: Mapped[float | None] = mapped_column(Float, comment="%")
    baffle_spacing: Mapped[float | None] = mapped_column(Float, comment="mm")
    baffle_inlet_spacing: Mapped[float | None] = mapped_column(Float, comment="mm")
    seal_strip_count: Mapped[int | None] = mapped_column(Integer)
    passlane_seal_rod_count: Mapped[int | None] = mapped_column(Integer)
    impingement_plate: Mapped[str | None] = mapped_column(String(10), comment="None/Yes")
    # §3.1.6 热阻分布 5
    thermal_resistance_shell: Mapped[float | None] = mapped_column(Float, comment="%")
    thermal_resistance_tube: Mapped[float | None] = mapped_column(Float, comment="%")
    thermal_resistance_fouling: Mapped[float | None] = mapped_column(Float, comment="%")
    thermal_resistance_metal: Mapped[float | None] = mapped_column(Float, comment="%")
    thermal_resistance_bond: Mapped[float | None] = mapped_column(Float, comment="% ACHE 专用")
    # === 3 新 JSONB（SUP-009 §3.1.3 + §3.1.7）===
    shell_params: Mapped[dict | None] = mapped_column(
        JSONB,
        comment=(
            "§3.1.3 壳程工艺物性"
            "（fluid_name/mass_flow/temp_in/out/density/viscosity/cp/k/"
            "vapor_wt_frac_in/out/liquid_wt_frac_in/out〔两相含量，"
            "用户 2026-12-12 裁决要显示；**HTRI 导入显式置 None**〕/"
            "pressure/pd/velocity/film_coef/fouling_res/...）"
        ),
    )
    tube_params: Mapped[dict | None] = mapped_column(
        JSONB, comment="§3.1.3 管程工艺物性（同 shell_params 结构）"
    )
    ache_params: Mapped[dict | None] = mapped_column(
        JSONB,
        comment=(
            "§3.1.7 ACHE 专属"
            "（fans/airside/fin/nozzle/airside_resistance_distribution）"
        ),
    )


class CvResult(TaggedRecordMixin, Base):
    """调节阀 Cv 选型/校核结果（cv_results 表，SPEC §3.2.1.6 + DICT V3.3）。

    业务：调节阀流量系数 Cv + 阀体口径 + 噪声 + 闪蒸判定（IEC 60534-2-1/8-3）；
    input_json/output_json JSONB 容器，含 sizing_method + 流体工况 +
    noise 完整 L_p/L_w 序列。

    PK 列名 = cv_id（DICT V3.3 §4.1，P5-0-4a rename 自 cv_calc_id）。
    v3_1 既有 stub 列（cv_value/flow_rate/pressure_drop/choked_flow）保留以防
    既有查询/测试引用；新字段由 cv_engine（Task 8）写入并启用。

    RECORD_TYPE_REGISTRY 注册键 = "CvResult"（P6-1 Task 7 / ADR-0031）。
    """

    __tablename__ = "cv_results"
    cv_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # 批 7 · TODO-336：无血缘模块的 CIA 扫描基线快照（compute_content_hash）
    hash_snapshot: Mapped[str | None] = mapped_column(
        String(64), comment="CIA 扫描基线快照（内容哈希 compute_content_hash；无血缘模块用，TODO-336）"
    )
    # 既有 v3_1 stub 列（保留；不被 cv_engine 写入）
    cv_value: Mapped[float] = mapped_column(Float)
    flow_rate: Mapped[float] = mapped_column(Float)
    pressure_drop: Mapped[float] = mapped_column(Float)
    choked_flow: Mapped[bool] = mapped_column(Boolean, default=False)
    input_json: Mapped[dict] = mapped_column(JSONB)
    output_json: Mapped[dict] = mapped_column(JSONB)
    # P6-1 Task 7: SPEC §3.2.1.6 字段平铺 21 列
    # 阀型 + 流体相（NOT NULL per SPEC §3.2.1.6）
    valve_type: Mapped[str] = mapped_column(
        String(32), comment="线性/等百分比/快开（SPEC §3.2.1.6）"
    )
    fluid_phase: Mapped[str] = mapped_column(
        String(16), comment="LIQUID/GAS/VAPOR/TWO_PHASE（SPEC §3.2.1.6）"
    )
    # 工况（NOT NULL per SPEC for P1/P2/T1）
    P1_pa: Mapped[float] = mapped_column(Float, comment="入口绝压 Pa（SPEC §3.2.1.6）")
    P2_pa: Mapped[float] = mapped_column(Float, comment="出口绝压 Pa（SPEC §3.2.1.6）")
    T1_k: Mapped[float] = mapped_column(Float, comment="入口温度 K（SPEC §3.2.1.6）")
    Q_m3_per_h: Mapped[float | None] = mapped_column(
        Float, comment="体积流量 m³/h（SPEC §3.2.1.6）"
    )
    # 物性（nullable per SPEC）
    rho: Mapped[float | None] = mapped_column(
        Float, comment="密度 kg/m³（SPEC §3.2.1.6，brief 短名）"
    )
    SG: Mapped[float | None] = mapped_column(
        Float, comment="相对密度（SPEC §3.2.1.6）"
    )
    FL: Mapped[float | None] = mapped_column(
        Float, comment="压力恢复系数（SPEC §3.2.1.6）"
    )
    xT: Mapped[float | None] = mapped_column(
        Float, comment="压差比系数（SPEC §3.2.1.6）"
    )
    gamma: Mapped[float | None] = mapped_column(
        Float, comment="比热比（SPEC §3.2.1.6）"
    )
    M: Mapped[float | None] = mapped_column(
        Float, comment="分子量 g/mol（SPEC §3.2.1.6，brief 短名）"
    )
    Z: Mapped[float | None] = mapped_column(
        Float, comment="压缩因子（SPEC §3.2.1.6）"
    )
    # 结果（NOT NULL per SPEC for Cv_calculated）
    Cv_calculated: Mapped[float] = mapped_column(
        Float, comment="计算 Cv（SPEC §3.2.1.6）"
    )
    Cv_selected: Mapped[float | None] = mapped_column(
        Float, comment="圆整到标准系列的 Cv（SPEC §3.2.1.6）"
    )
    # 状态 Boolean（NOT NULL per SPEC for choked）
    choked: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="是否阻塞流（SPEC §3.2.1.6）",
    )
    cavitation: Mapped[bool] = mapped_column(
        Boolean, default=False, comment="液体空化标记（SPEC §3.2.1.6）"
    )
    flashing: Mapped[bool] = mapped_column(
        Boolean, default=False, comment="液体闪蒸标记（SPEC §3.2.1.6）"
    )
    noise_sil_db: Mapped[float | None] = mapped_column(
        Float, comment="简化法噪音 dB（SPEC §3.2.1.6）"
    )
    # 标准代码（NOT NULL per SPEC；SPEC §3.2.1.6 line 1283 VARCHAR(16)）
    # 默认值由 CvEngine 注入；ORM 层无 server_default（防止写空值）
    standard_profile_code: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default="IEC_60534",
        comment="IEC_60534（GB/T 4213 等同采用；C-07 评审委员会裁决 2026-09-24）",
    )
    # 设计阶段（OPEN-009 + PsvResult 同模式）
    design_stage: Mapped[DesignStage] = mapped_column(
        Enum(DesignStage, name="design_stage_enum", native_enum=True),
        nullable=False,
        default=DesignStage.BASIC,
        comment="设计阶段 BASIC/DETAIL（OPEN-009）",
    )
    # P6-4 Task 5 (C-24 Masonelian fl; SPEC §3.2.1.5 Eq.5)
    # V1.2 D3 严格：仅加 1 列 nullable masonelian_model；fl / flash_steam_rate_kg_s
    # 走 output_json JSONB 容器（cerebrum.md Do-Not-Repeat：避免 alembic 单列迁移开销）。
    # 3 模型并存：MASONELIAN_1973（默认）/ CHAPMAN_JANS / TONG。
    masonelian_model: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
        comment=(
            "Masonelian fl 模型口径 [SPEC §3.2.1.5]："
            "MASONELIAN_1973（默认 Eq.5）/ CHAPMAN_JANS / TONG"
        ),
    )

    # 批 4b（TODO-026）：PCS-DICT-007-SUP-004 §2.1 数据表子结构（客户端透传容器）
    data_sheet_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="PCS-DICT-007-SUP-004 §2.1 valve_data_sheet_json（客户端透传）",
    )

    __table_args__ = (
        Index("ix_cv_results_record_hash", "record_hash"),
        Index("ix_cv_results_standard_profile_code", "standard_profile_code"),
    )


class RestrictionResult(TaggedRecordMixin, Base):
    """限流孔板计算结果（restriction_results 表，SPEC §3.2.2.6 + DICT V3.3）。

    业务：限流孔板孔径+压降+多孔板组合判定（ISO 5167-2/-3/-4）；
    input_json/output_json JSONB 容器，含 sizing_method + 流体工况 +
    阻塞流/闪蒸判定 + 多级降压级数 stages。

    PK 列名 = orifice_id（DICT V3.3 §4.1，P5-0-4a rename 自 orifice_calc_id）。
    v3_1 既有 stub 列 restriction_type 保留以防既有查询/测试引用；新字段由
    cv_engine（Task 8）写入并启用。

    RECORD_TYPE_REGISTRY 注册键 = "RestrictionResult"（P6-1 Task 7 / ADR-0031）。
    """

    __tablename__ = "restriction_results"
    orifice_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # 既有 v3_1 stub 列（保留；不被 cv_engine 写入）
    restriction_type: Mapped[str] = mapped_column(String(30), comment="ORIFICE/PLATE/...")
    input_json: Mapped[dict] = mapped_column(JSONB)
    output_json: Mapped[dict] = mapped_column(JSONB)
    # P6-1 Task 7: SPEC §3.2.2.6 字段平铺 13 列
    # 装置类型（NOT NULL per SPEC §3.2.2.6）
    device_type: Mapped[str] = mapped_column(
        String(32), comment="ORIFICE/VENTURI/NOZZLE/MULTI_STAGE（§3.2.2.6）"
    )
    # 几何（NOT NULL per SPEC for D/d/beta/C）
    D_pipe_m: Mapped[float] = mapped_column(
        Float, comment="管道内径 m（SPEC §3.2.2.6）"
    )
    d_solved_m: Mapped[float] = mapped_column(
        Float, comment="求解的孔径 m（SPEC §3.2.2.6）"
    )
    beta_ratio: Mapped[float] = mapped_column(
        Float, comment="d/D（SPEC §3.2.2.6）"
    )
    C_discharge: Mapped[float] = mapped_column(
        Float, comment="流出系数（SPEC §3.2.2.6）"
    )
    # 可膨胀性 / 雷诺数（nullable per SPEC）
    epsilon: Mapped[float | None] = mapped_column(
        Float, comment="可膨胀性系数（SPEC §3.2.2.6）"
    )
    Re_D: Mapped[float | None] = mapped_column(
        Float, comment="雷诺数（SPEC §3.2.2.6）"
    )
    # 压差（NOT NULL per SPEC for delta_P_pa）
    delta_P_pa: Mapped[float] = mapped_column(
        Float, comment="压差 Pa（SPEC §3.2.2.6）"
    )
    delta_omega_pa: Mapped[float | None] = mapped_column(
        Float, comment="永久压损 Pa（SPEC §3.2.2.6）"
    )
    # 状态 Boolean / Integer
    choked: Mapped[bool] = mapped_column(
        Boolean, default=False, comment="阻塞流（SPEC §3.2.2.6）"
    )
    flashing: Mapped[bool] = mapped_column(
        Boolean, default=False, comment="闪蒸（SPEC §3.2.2.6）"
    )
    stages: Mapped[int | None] = mapped_column(
        Integer, comment="多级时级数（SPEC §3.2.2.6）"
    )
    # 设计阶段（OPEN-009 + PsvResult 同模式）
    design_stage: Mapped[DesignStage] = mapped_column(
        Enum(DesignStage, name="design_stage_enum", native_enum=True),
        nullable=False,
        default=DesignStage.BASIC,
        comment="设计阶段 BASIC/DETAIL（OPEN-009）",
    )

    # 批 4b（TODO-026）：PCS-DICT-007-SUP-013 §2.1 数据表子结构（客户端透传容器）
    data_sheet_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="PCS-DICT-007-SUP-013 §2.1 restriction_orifice_datasheet_json（客户端透传）",
    )

    __table_args__ = (
        Index("ix_restriction_results_record_hash", "record_hash"),
    )


class CoolingTowerResult(TaggedRecordMixin, RecordMixin, Base):
    """COOL_TOWER 冷却塔计算结果（cooling_tower_results 表，P6-2 Task 18 重构）。

    业务：Merkel 热力 / 循环水量 / 补充水量 / 风机功率。
    SPEC §3.2.4 + PCS-DICT-007 §SUP-012（data_sheet_json 14 子结构）。

    字段双轨：5 平铺 Float（duty/water_flow/makeup/fan_power/merkel_integral）
    + JSONB 容器（data_sheet_json 14 子结构 + 通用 input/output）。
    standard_profile_code 默认 CTI_ATC_105（C-07 锁定 String(16)）。

    RECORD_TYPE_REGISTRY 注册键 = "CoolingTowerResult"（P6-2 Task 18）。
    """

    __tablename__ = "cooling_tower_results"
    cooling_tower_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # 批 7 · TODO-336：无血缘模块的 CIA 扫描基线快照（compute_content_hash）
    hash_snapshot: Mapped[str | None] = mapped_column(
        String(64), comment="CIA 扫描基线快照（内容哈希 compute_content_hash；无血缘模块用，TODO-336）"
    )
    # 溯源
    standard_profile_code: Mapped[str] = mapped_column(
        String(16), nullable=False, default="CTI_ATC_105",
        comment="CTI_ATC_105（SPEC §3.2.4 默认；C-07 String(16) 锁定）",
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False,
        comment="MERKEL / WATER_BALANCE / FAN_POWER / HEAT_AGGREGATE",
    )
    tower_type: Mapped[str | None] = mapped_column(
        String(32), nullable=True,
        comment="COUNTERFLOW_MECH / CROSSFLOW_MECH / NATURAL_DRAFT",
    )
    # ⚠️ **批 Q · TODO-269**：本行结果的**基准大气压**（Pa）⇒ ⇒ ⇒ **写入时钉死**
    # ⇒ ⇒ ⇒ 事后改项目 BEDD 气压**不再让历史行含义漂移**（与 `streams.atmosphere_pa`
    # 同语义 · 迁移 `p10_015`）⇒ ⇒ ⇒ NULL = 存量行（未回填）⇒ 读时回落
    # 「项目当前基准」（见 `app/services/atmosphere.py`）。
    atmosphere_pa: Mapped[float | None] = mapped_column(
        Float, comment="该行结果的基准大气压 Pa（写入时钉死）"
    )
    # ⚠️ **批 S2j · TODO-271**：本行结果的**基准来源**（用户裁决 D3-甲）
    # ⇒ ⇒ ⇒ 与 `atmosphere_pa` **成对** ⇒ ⇒ ⇒ 事后能答「这行算的是
    # 项目 BEDD 还是标准回落」（批 Q 只钉了**值**、没钉**来源** ⇒ 半截口径）。
    atmosphere_source: Mapped[str | None] = mapped_column(
        String(16), comment="该行结果的基准大气压来源（PROJECT_BEDD / STANDARD）"
    )
    # ⚠️ **批 S2j · TODO-271**：**Merkel 的 4 个入参**（用户裁决 D1-A）
    # ⇒ ⇒ ⇒ 落库 ⇒ ⇒ ⇒ 服务端可**重算 + 校验** `merkel_integral`
    # ⇒ ⇒ ⇒ 行**自解释**（事后能复算这个 KaV/L）。
    # ⚠️ **可空** ⇒ ⇒ ⇒ NULL = 存量行（**没有「入参」这个事实** ⇒ 不编造历史）。
    merkel_t1_c: Mapped[float | None] = mapped_column(
        Float, comment="Merkel 入参 t1_c（进水温度 ℃）"
    )
    merkel_t2_c: Mapped[float | None] = mapped_column(
        Float, comment="Merkel 入参 t2_c（出水温度 ℃）"
    )
    merkel_ia_kj_kg: Mapped[float | None] = mapped_column(
        Float, comment="Merkel 入参 ia_kj_kg（空气焓 kJ/kg 干空气）"
    )
    merkel_l_g_ratio: Mapped[float | None] = mapped_column(
        Float, comment="Merkel 入参 l_g_ratio（水气比 L/G，无量纲）"
    )
    # 结果（5 平铺字段 + SUP-012 §3）
    duty_kw: Mapped[float | None] = mapped_column(Float, comment="kW")
    water_flow_m3h: Mapped[float | None] = mapped_column(Float, comment="m³/h")
    makeup_water_m3h: Mapped[float | None] = mapped_column(Float, comment="m³/h")
    fan_power_kw: Mapped[float | None] = mapped_column(Float, comment="kW")
    merkel_integral: Mapped[float | None] = mapped_column(Float, comment="Merkel 积分值")
    # JSONB
    data_sheet_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="PCS-DICT-007 SUP-012 §3 14 子结构 data sheet",
    )
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参（业务子结构）")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参（业务子结构）")

    __table_args__ = (
        Index("ix_cooling_tower_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_cooling_tower_results_tag_per_project",
        ),
    )


class PsychroResult(TaggedRecordMixin, RecordMixin, Base):
    """PSYCHRO 湿空气计算结果（psychro_results 表，P6-2 Task 18 重构）。

    业务：CoolProp HumidAir 包装 — 含湿量 / 露点 / 湿球 / 焓 / 比容 / 冷却盘管。
    SPEC §3.2.5 + PCS-DICT-005 §4（6 calc_type）。

    字段双轨：7 平铺 Float（6 calc_type 各自 result + sensible/latent heat）+
    JSONB 容器。coolprop_version 字段溯源 CoolProp 库版本（如 "6.6.0"）。
    standard_profile_code 默认 ASHRAE_FUND_2021（C-07 锁定 String(16)）。

    P6-4 Task 4（C-17 显式水含量）：4 nullable 业务字段（饱和 W 三单位 +
    饱和温度），仅 PATCH/SATURATION_W_CALC 等显式 calc_type 落库时填；
    既有 calc_type（HUMIDITY_RATIO 等）保持 NULL。

    RECORD_TYPE_REGISTRY 注册键 = "PsychroResult"（P6-2 Task 18）。
    """

    __tablename__ = "psychro_results"
    psychro_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # 批 7 · TODO-336：无血缘模块的 CIA 扫描基线快照（compute_content_hash）
    hash_snapshot: Mapped[str | None] = mapped_column(
        String(64), comment="CIA 扫描基线快照（内容哈希 compute_content_hash；无血缘模块用，TODO-336）"
    )
    # 溯源
    standard_profile_code: Mapped[str] = mapped_column(
        String(16), nullable=False, default="ASHRAE_FUND_2021",
        comment="ASHRAE_FUND_2021（SPEC §3.2.5 默认；C-07 String(16) 锁定）",
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False,
        comment=(
            "HUMIDITY_RATIO / DEW_POINT / WET_BULB / ENTHALPY / "
            "SPECIFIC_VOLUME / COOLING_COIL / SATURATION_W_CALC"
        ),
    )
    coolprop_version: Mapped[str | None] = mapped_column(
        String(16), nullable=True, comment="CoolProp 版本（如 6.6.0）；record_hash 反射自动含",
    )
    # ⚠️ **批 Q · TODO-269**：本行结果的**基准大气压**（Pa）⇒ ⇒ ⇒ **写入时钉死**
    # ⇒ ⇒ ⇒ 事后改项目 BEDD 气压**不再让历史行含义漂移**（与 `streams.atmosphere_pa`
    # 同语义 · 迁移 `p10_015`）⇒ ⇒ ⇒ NULL = 存量行（未回填）⇒ 读时回落
    # 「项目当前基准」（见 `app/services/atmosphere.py`）。
    atmosphere_pa: Mapped[float | None] = mapped_column(
        Float, comment="该行结果的基准大气压 Pa（写入时钉死）"
    )
    # ⚠️ **批 S2j · TODO-271**：本行结果的**基准来源**（用户裁决 D3-甲）
    # ⇒ ⇒ ⇒ 与 `atmosphere_pa` **成对** ⇒ ⇒ ⇒ 事后能答「这行算的是
    # 项目 BEDD 还是标准回落」（批 Q 只钉了**值**、没钉**来源** ⇒ 半截口径）。
    atmosphere_source: Mapped[str | None] = mapped_column(
        String(16), comment="该行结果的基准大气压来源（PROJECT_BEDD / STANDARD）"
    )
    # 结果（6 calc_type 各自的 result float + cooling_coil 双轨）
    humidity_ratio_kg_kg: Mapped[float | None] = mapped_column(Float, comment="kg/kg")
    dew_point_c: Mapped[float | None] = mapped_column(Float, comment="°C")
    wet_bulb_c: Mapped[float | None] = mapped_column(Float, comment="°C")
    enthalpy_kj_kg: Mapped[float | None] = mapped_column(Float, comment="kJ/kg")
    specific_volume_m3_kg: Mapped[float | None] = mapped_column(Float, comment="m³/kg")
    sensible_heat_kw: Mapped[float | None] = mapped_column(Float, comment="显热 kW（cooling_coil）")
    latent_heat_kw: Mapped[float | None] = mapped_column(Float, comment="潜热 kW（cooling_coil）")
    # P6-4 Task 4（C-17 显式水含量 4 列 nullable）
    saturation_w_kg_kg: Mapped[float | None] = mapped_column(
        Float, comment="饱和水含量 kg 水/kg 干空气（SATURATION_W_CALC 专用；SPEC §3.2.5 §3.9.2）",
    )
    saturation_w_mg_sm3: Mapped[float | None] = mapped_column(
        Float, comment="饱和水含量 mg 水/Sm³ 干空气（SATURATION_W_CALC；西欧常用）",
    )
    saturation_w_lb_per_mmscf: Mapped[float | None] = mapped_column(
        Float, comment="饱和水含量 lb 水/MMscf 干空气（SATURATION_W_CALC；北美常用）",
    )
    saturation_T_c: Mapped[float | None] = mapped_column(
        Float, comment="饱和温度 °C（SATURATION_W_CALC；service 入参温度回显）",
    )
    # JSONB
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参（业务子结构）")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参（业务子结构）")

    __table_args__ = (
        Index("ix_psychro_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_psychro_results_tag_per_project",
        ),
    )



class HeatingValueResult(TaggedRecordMixin, RecordMixin, Base):
    """COMMON 气体热值计算结果（heating_value_results 表）。

    业务：GPSA FIG. 23-2 + API 5B6 公式法（C-06 / SPEC §3.2.3.6）。
    与 ``CommonService.calculate_gas_heating_value`` 输出一一对应；
    保存时由服务端按 compositions 重算后落库（客户端不得伪造结果）。

    RECORD_TYPE_REGISTRY 注册键 = "HeatingValueResult"（送审/审批复用 9 态工作流）。
    """

    __tablename__ = "heating_value_results"
    heating_value_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    hash_snapshot: Mapped[str | None] = mapped_column(
        String(64),
        comment="CIA 扫描基线快照（内容哈希 compute_content_hash；无血缘模块用，TODO-336）",
    )
    # 溯源
    standard_profile_code: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="GPSA_FIG_23_2",
        comment="标准档（默认 GPSA_FIG_23_2；C-07 String(16) 锁定）",
    )
    calc_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="GAS_HEATING_VALUE",
        comment="计算类型（GAS_HEATING_VALUE）",
    )
    excess_air_pct: Mapped[float | None] = mapped_column(
        Float, comment="过量空气百分比（0 = 化学计量）"
    )
    # 结果（平铺字段，对应 HeatingValueResult dataclass）
    feed_mw_kg_per_kmol: Mapped[float | None] = mapped_column(
        Float, comment="进料平均分子量 kg/kmol"
    )
    hhv_mj_per_sm3: Mapped[float | None] = mapped_column(
        Float, comment="高位热值 MJ/sm³"
    )
    hhv_btu_per_scf: Mapped[float | None] = mapped_column(
        Float, comment="高位热值 BTU/SCF"
    )
    lhv_mj_per_sm3: Mapped[float | None] = mapped_column(
        Float, comment="低位热值 MJ/sm³"
    )
    lhv_btu_per_scf: Mapped[float | None] = mapped_column(
        Float, comment="低位热值 BTU/SCF"
    )
    stoichiometric_air_sm3_per_sm3: Mapped[float | None] = mapped_column(
        Float, comment="化学计量空气 sm³ 空气/sm³ 燃料"
    )
    flue_gas_sm3_per_sm3: Mapped[float | None] = mapped_column(
        Float, comment="完全燃烧烟气 sm³ 烟气/sm³ 燃料"
    )
    flue_gas_mw_kg_per_kmol: Mapped[float | None] = mapped_column(
        Float, comment="烟气平均分子量 kg/kmol"
    )
    # JSONB
    flue_gas_composition: Mapped[dict | None] = mapped_column(
        JSONB, comment="烟气体积分数（CO2/H2O/SO2/N2/O2）"
    )
    formula_ref: Mapped[dict | None] = mapped_column(
        JSONB, comment="CAS → 数据来源标记"
    )
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参（compositions/excess_air_pct）")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参（计算结果完整快照）")

    __table_args__ = (
        Index("ix_heating_value_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id",
            "tag_number",
            name="uq_heating_value_results_tag_per_project",
        ),
    )


class OpenChannelResult(TaggedRecordMixin, Base):
    """明渠流计算结果（open_channel_results 表，P6-3 Task 30 扩展）。

    业务：矩形/梯形/圆形明渠均匀流+临界水深+水跃+能量损失；
    SPEC §3.2.6 — manning 公式+临界水深+水跃判定。

    P6-3 Task 30 补齐派生字段（仅追加 nullable，不漂移既有 7 字段）：
    critical_depth / froude_number / manning_n / hydraulic_radius +
    jump 三件套（jump_type / conjugate_depth / energy_loss）。
    Task 31（manning/section/critical/jump 4 模块）将消费这些字段落库。
    """

    __tablename__ = "open_channel_results"
    open_channel_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # 批 7 · TODO-336：无血缘模块的 CIA 扫描基线快照（compute_content_hash）
    hash_snapshot: Mapped[str | None] = mapped_column(
        String(64), comment="CIA 扫描基线快照（内容哈希 compute_content_hash；无血缘模块用，TODO-336）"
    )
    # 既有 7 业务字段（v3.1 stub，P6-3 Task 30 不漂移）
    channel_type: Mapped[str] = mapped_column(String(30), comment="RECT/TRAP/CIRC（SPEC §3.2.6）")
    cross_section_json: Mapped[dict] = mapped_column(
        JSONB, comment="{bottom_width, side_slope, diameter}（SPEC §3.2.6）"
    )
    flow_rate: Mapped[float] = mapped_column(Float, comment="m³/s")
    depth: Mapped[float] = mapped_column(Float, comment="m（正常水深）")
    velocity: Mapped[float] = mapped_column(Float, comment="m/s")
    slope: Mapped[float] = mapped_column(Float, comment="m/m（水力坡度）")
    # P6-3 Task 30 派生字段（SPEC §3.2.6；Task 31 manning/section/critical/jump 落库）
    critical_depth: Mapped[float | None] = mapped_column(Float, comment="m（临界水深）")
    froude_number: Mapped[float | None] = mapped_column(Float, comment="Fr 弗劳德数")
    manning_n: Mapped[float | None] = mapped_column(Float, comment="糙率")
    hydraulic_radius: Mapped[float | None] = mapped_column(Float, comment="m 水力半径")
    # 水跃（Task 31 jump 模块落库用）
    jump_type: Mapped[str | None] = mapped_column(
        String(16), comment="NONE/UNDROWNED/DROWNED"
    )
    conjugate_depth: Mapped[float | None] = mapped_column(Float, comment="m 水跃共轭水深")
    energy_loss: Mapped[float | None] = mapped_column(Float, comment="m 水跃能量损失")


class FiltrationResult(TaggedRecordMixin, Base):
    """过滤设备选型/校核结果（filtration_results 表，P6-3 Task 30 扩展）。

    业务：Ruth 恒压/恒速过滤 + Ergun 深层过滤；SPEC §3.2.7。
    既有 4 业务字段 + P6-3 Task 30 补齐 6 派生字段（media 五件套 + filter_velocity）。
    Task 33/34（ruth 恒压 / ruth 恒速 / ergun 3 模块）将消费这些字段落库。
    """

    __tablename__ = "filtration_results"
    filter_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # 既有 4 业务字段（v3.1 stub，P6-3 Task 30 不漂移）
    filter_type: Mapped[str] = mapped_column(
        String(30),
        comment="RUTH_CONST_PRESSURE/RUTH_CONST_RATE/ERGUN_DEEP_BED（SPEC §3.2.7）",
    )
    area: Mapped[float] = mapped_column(Float, comment="m² 过滤面积")
    cycle_time: Mapped[float] = mapped_column(Float, comment="h 过滤周期")
    pressure_drop: Mapped[float] = mapped_column(Float, comment="Pa 压降")
    # P6-3 Task 30 派生字段（SPEC §3.2.7；Task 33/34 落库）
    media_type: Mapped[str | None] = mapped_column(
        String(32), comment="SAND/ANTHRACITE/CARBON/RUTH_FILTER_CLOTH/ERGUN_PACKING"
    )
    cake_resistance_alpha: Mapped[float | None] = mapped_column(
        Float, comment="m/kg Ruth 滤饼比阻"
    )
    specific_resistance_r0: Mapped[float | None] = mapped_column(
        Float, comment="1/m Ruth 单位阻力"
    )
    permeability_k: Mapped[float | None] = mapped_column(
        Float, comment="m² Ergun 渗透率"
    )
    porosity_eps: Mapped[float | None] = mapped_column(
        Float, comment="0~1 Ergun 孔隙率"
    )
    filter_velocity: Mapped[float | None] = mapped_column(
        Float, comment="m/s 过滤速率"
    )
    # 批 4b（TODO-026）：PCS-DICT-007 §9.1 数据表子结构（客户端透传容器）
    data_sheet_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="PCS-DICT-007 第九部分 §9.1 filtration_data_sheet_json（客户端透传）",
    )


class CostEstResult(Base):
    """成本估算结果（cost_est_results 表，P6-3 Task 30 扩展）。

    cost_est 与设备一对一，不带 sign_status（跟随所属设备）。
    SPEC §3.2.8 — 六十法则 + CEPCI 调整。

    P6-3 Task 30 补齐 6 派生字段（base_cost / CEPCI 双件套 + scaling_exponent
    + correlation_source）。Task 35（六十法则 + CEPCI 调整模块）将消费这些
    字段落库。

    ⚠️ **`project_id` 是 P9A-5 Task B（TODO-061）补的**：本表原先**没有**
    任何项目隔离键 ⇒ `cost_est.py` 的 8 个端点全都没有项目鉴权，且
    `GET /results` 不传参时整表返回（跨项目读泄漏）。
    ⚠️ 它是**冗余**列（设备本身已带 project）⇒ 唯一同步点是**创建路径从
    equipment 复制**（`cost_est_persist_service._ensure_equipment_exists`
    返回 project_id）⇒ 漂移路径「设备改项目」当前**不存在任何端点**。
    ⚠️ 仍**不补** `workspace_id` / `sign_status` / `updated_at` ——
    本表的设计是「1:1 跟随设备、状态跟设备」，补那三列是另一套设计。
    """

    __tablename__ = "cost_est_results"
    cost_est_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    equipment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("equipment_list.equipment_id"), unique=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.project_id"),
        index=True,
        comment="项目 ID（取自 equipment_list.project_id；项目隔离键）",
    )
    # 既有 4 业务字段（v3.1 stub，P6-3 Task 30 不漂移）
    estimated_cost: Mapped[float] = mapped_column(Numeric(18, 2), comment="估算成本")
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    cost_index_year: Mapped[int] = mapped_column(Integer, comment="目标年（CEPCI 索引年）")
    # P6-3 Task 30 派生字段（SPEC §3.2.8；Task 35 落库）
    base_cost: Mapped[float | None] = mapped_column(Numeric(18, 2), comment="基准年成本")
    base_year: Mapped[int | None] = mapped_column(Integer, comment="基准年")
    cepci_index_base: Mapped[float | None] = mapped_column(Float, comment="基准年 CEPCI")
    cepci_index_target: Mapped[float | None] = mapped_column(Float, comment="目标年 CEPCI")
    correlation_source: Mapped[str | None] = mapped_column(
        String(64), comment="关联式来源（如 'Garrett1989_表5-21'）"
    )
    scaling_exponent: Mapped[float | None] = mapped_column(
        Float, comment="缩放指数 n（六十法则 0.6 典型）"
    )
    # P9A-4 D0（ADR-0048 §⑥）：并发令牌。cost_est_results 是唯一
    # 「可编辑 ∧ 无任何并发令牌」的结果表（PATCH 无 sign_status 门禁）⇒
    # Redis 降级时它最容易两人同时改。列形状与全库另外 25 张表**完全同形**
    # （String(64) NOT NULL default ''），空串 = 未计算。
    # ⚠️ 16 是**值**的长度（calc_lineage._HASH_PREFIX），不是列宽。
    record_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="",
        comment="SHA-256，数值规范化舍入 6 位有效数字，仅设计参数参与；未计算时空串",
    )
    # 批 4b（TODO-026）：SUP-014 §2.1 数据表子结构（客户端透传容器）
    data_sheet_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="PCS-DICT-007-SUP-014 §2.1 cost_estimate_json（客户端透传）",
    )
    created_at = mapped_column(DateTime(timezone=True))


class ThermosiphonCirculationResult(RecordMixin, Base):
    """热虹吸循环安装高度计算结果（SUP-010 §3.5，thermosiphon_circulation_results）。

    卧式/立式热虹吸蒸汽发生器（自循环）壳程压力平衡，求汽包与蒸汽发生器标高差。
    数据来源：132汽包安装高度计算(2014.6.12).xls（6 sheet：E-106/E-206/E-207/二中
    卧式 4 + 外取热器/R-104 立式 2），见 SUP-010 §2.1.3 gap 分析。

    决策说明：
    - RecordMixin 而非 TaggedRecordMixin（业务位号字段是 equipment_tag 非
      tag_number；tag_number 留空，与 column_sizing / mixer_results 同模式）。
      (project_id, equipment_tag) 唯一性由 DB UNIQUE + service 层共同强制。
    - DDL 列名保留 SUP-010 §3.5 逐字命名（shell_diameter 等，不带单位后缀）；
      单位后缀（_m / _kgs / _kg_m3）只在 service / schema 层显式
      （工艺室 §5.2 要求，DDL 层不强制）。
    - 4 个 JSONB 容器按 §3.5 逐字命名：inlet_pipe_params / outlet_pipe_params /
      shell_side_params / other_params。formula_ref / input_json / output_json
      只在 service / schema 层（P5-0 sibling 模式），不入 DDL。

    平衡式（service 层，m 液柱基准；GPSA §20.4 壳程压力平衡）：
        Hx·[(ρ_drum - ρ_shell)/ρ_drum - ΣP12] = ΣP11
    其中 P11 = 沿程/局部损失常数项（m），P12 = 随 Hx 线性增长的几何项系数（m/m）。
    """

    __tablename__ = "thermosiphon_circulation_results"
    __table_args__ = (
        # SUP-010 §3.5 UNIQUE(project_id, equipment_tag)
        UniqueConstraint(
            "project_id", "equipment_tag", name="uq_thermosiphon_circulation_results_tag"
        ),
        CheckConstraint(
            "circulation_type IN ('HORIZONTAL', 'VERTICAL')",
            name="thermosiphon_circulation_type_chk",
        ),
        CheckConstraint(
            "check_result IS NULL OR check_result IN ('PASS', 'FAIL')",
            name="thermosiphon_check_result_chk",
        ),
        CheckConstraint(
            "safety_factor > 0", name="thermosiphon_safety_factor_chk"
        ),
        CheckConstraint(
            "shell_diameter IS NULL OR shell_diameter > 0",
            name="thermosiphon_shell_diameter_chk",
        ),
        CheckConstraint(
            "drum_diameter IS NULL OR drum_diameter > 0",
            name="thermosiphon_drum_diameter_chk",
        ),
        CheckConstraint(
            "drum_liquid_level IS NULL OR drum_liquid_level >= 0",
            name="thermosiphon_drum_liquid_level_chk",
        ),
        CheckConstraint(
            "circulation_drive_ratio IS NULL OR circulation_drive_ratio > 0",
            name="thermosiphon_drive_ratio_chk",
        ),
    )

    thermosiphon_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    # 基本标识（SUP-010 §3.5）
    equipment_tag: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="蒸汽发生器编号（如 E-106）"
    )
    equipment_name: Mapped[str | None] = mapped_column(
        String(200), comment="设备名称"
    )
    circulation_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        comment="循环类型：HORIZONTAL / VERTICAL（XLS 立式 2 sheet 带 Martinelli 参数）",
    )
    # 主要几何参数
    shell_diameter: Mapped[float | None] = mapped_column(
        Float, comment="壳体壳径 Ds（m）"
    )
    drum_diameter: Mapped[float | None] = mapped_column(
        Float, comment="汽包直径（m）"
    )
    drum_liquid_level: Mapped[float | None] = mapped_column(
        Float, comment="汽包液位高 H1（m）"
    )
    # 计算结果
    installation_height_calc: Mapped[float | None] = mapped_column(
        Float, comment="计算安装高度 Hx（m）"
    )
    installation_height_final: Mapped[float | None] = mapped_column(
        Float, comment="最终安装高度 Hxo（取 1.5 倍余量，m）"
    )
    safety_factor: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=1.5,
        server_default=text("1.5"),
        comment="安全余量倍数（SUP-010 §3.5 default 1.5）",
    )
    check_result: Mapped[str | None] = mapped_column(
        String(20), comment="校核结果：PASS / FAIL"
    )
    circulation_drive_ratio: Mapped[float | None] = mapped_column(
        Float,
        comment="（立式）循环推动力 / 总压力降之比；SUP-010 §2.1.3 立式特有列",
    )
    # 详细参数 JSONB（适应卧式 / 立式差异；SUP-010 §3.5 逐字命名）
    inlet_pipe_params: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="入口管线参数 {mass_flow_kg_per_h, density_kg_per_m3, velocity_m_per_s, "
        "inner_diam_m, equivalent_length_m, friction_factor, reynolds, "
        "pressure_drop_const, pressure_drop_coeff}",
    )
    outlet_pipe_params: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="出口管线参数（inlet 基础上增 vapor_fraction / mixture_density / "
        "mixture_viscosity）",
    )
    shell_side_params: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="壳程参数 {avg_density, static_head, friction_drop, flow_area, "
        "baffle_spacing, baffle_count}",
    )
    other_params: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="其他参数（立式特有 Martinelli Xtt / φ / 混合密度 / 沸腾区压降 / "
        "动能损失）",
    )


class BreathingValveResult(TaggedRecordMixin, RecordMixin, Base):
    """PSV 呼吸阀选型结果（breathing_valve_results 表，批 A）。

    入口：calc_breathing_valve_from_normal_venting（024 normal/thermal → 选型）。
    RECORD_TYPE_REGISTRY 键 = "BreathingValveResult"。
    """

    __tablename__ = "breathing_valve_results"
    breathing_valve_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PSV_BREATHING_VALVE",
        comment="计算类型（PSV_BREATHING_VALVE）",
    )
    # 入参（024 normal/thermal + 设计压力）
    tank_capacity_m3: Mapped[float | None] = mapped_column(Float, comment="储罐容量 m³")
    max_liquid_outflow_m3_h: Mapped[float | None] = mapped_column(Float, comment="最大液体流出 m³/h")
    max_liquid_inflow_m3_h: Mapped[float | None] = mapped_column(Float, comment="最大液体流入 m³/h")
    flash_point_above_37p8_c: Mapped[bool | None] = mapped_column(Boolean, comment="闪点/沸点分类")
    input_thermal_inbreathing_selected_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：选定热吸入 Nm³/h")
    input_thermal_outbreathing_selected_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：选定热呼出 Nm³/h")
    p_design_pa: Mapped[float | None] = mapped_column(Float, comment="储罐设计压力 Pa")
    # 结果：024 normal/thermal
    normal_inbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="正常吸入 Nm³/h")
    normal_outbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="正常呼出 Nm³/h")
    thermal_inbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="热吸入 F34 Nm³/h")
    thermal_inbreathing_table_m3_h: Mapped[float | None] = mapped_column(Float, comment="热吸入表值 Nm³/h")
    thermal_inbreathing_best_fit_m3_h: Mapped[float | None] = mapped_column(Float, comment="热吸入最佳拟合 Nm³/h")
    thermal_inbreathing_selected_m3_h: Mapped[float | None] = mapped_column(Float, comment="热吸入选定值 Nm³/h")
    thermal_outbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="热呼出 F36 Nm³/h")
    thermal_outbreathing_table_m3_h: Mapped[float | None] = mapped_column(Float, comment="热呼出表值 Nm³/h")
    thermal_outbreathing_selected_m3_h: Mapped[float | None] = mapped_column(Float, comment="热呼出选定值 Nm³/h")
    total_normal_inbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="总正常吸入 Nm³/h")
    total_normal_outbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="总正常呼出 Nm³/h")
    total_normal_venting_m3_h: Mapped[float | None] = mapped_column(Float, comment="总正常通风 Nm³/h")
    total_normal_venting_basis: Mapped[str | None] = mapped_column(String(20), comment="通风控制侧 inbreathing/outbreathing")
    venting_formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="024 公式溯源")
    # 结果：呼吸阀选型
    pressure_setting_pa: Mapped[float | None] = mapped_column(Float, comment="正压起跳压力 Pa")
    vacuum_setting_pa: Mapped[float | None] = mapped_column(Float, comment="负压起跳压力 Pa")
    recommended_size_inches: Mapped[str | None] = mapped_column(String(8), comment="推荐尺寸 inches")
    inbreath_capacity_m3h: Mapped[float | None] = mapped_column(Float, comment="吸气能力 m³/h")
    outbreath_capacity_m3h: Mapped[float | None] = mapped_column(Float, comment="排气能力 m³/h")
    required_inbreath_m3h: Mapped[float | None] = mapped_column(Float, comment="所需吸气量 m³/h")
    required_outbreath_m3h: Mapped[float | None] = mapped_column(Float, comment="所需排气量 m³/h")
    capacity_sufficient: Mapped[bool | None] = mapped_column(Boolean, comment="所选尺寸是否满足需求")
    valve_formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="选型公式溯源")
    # 完整快照
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_breathing_valve_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_breathing_valve_results_tag_per_project",
        ),
    )


class Api2000NormalVentingResult(TaggedRecordMixin, RecordMixin, Base):
    """API 2000 正常/热呼吸结果（api2000_normal_venting_results 表，批 A）。"""

    __tablename__ = "api2000_normal_venting_results"
    api2000_normal_venting_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="API2000_NORMAL_VENTING",
        comment="计算类型（API2000_NORMAL_VENTING）",
    )
    # 入参
    tank_capacity_m3: Mapped[float | None] = mapped_column(Float, comment="储罐容量 m³")
    max_liquid_outflow_m3_h: Mapped[float | None] = mapped_column(Float, comment="最大液体流出 m³/h")
    max_liquid_inflow_m3_h: Mapped[float | None] = mapped_column(Float, comment="最大液体流入 m³/h")
    flash_point_above_37p8_c: Mapped[bool | None] = mapped_column(Boolean, comment="闪点/沸点分类")
    input_thermal_inbreathing_selected_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：选定热吸入 Nm³/h")
    input_thermal_outbreathing_selected_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：选定热呼出 Nm³/h")
    # 结果
    normal_inbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="正常吸入 Nm³/h")
    normal_outbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="正常呼出 Nm³/h")
    thermal_inbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="热吸入 F34 Nm³/h")
    thermal_inbreathing_table_m3_h: Mapped[float | None] = mapped_column(Float, comment="热吸入表值 Nm³/h")
    thermal_inbreathing_best_fit_m3_h: Mapped[float | None] = mapped_column(Float, comment="热吸入最佳拟合 Nm³/h")
    thermal_inbreathing_selected_m3_h: Mapped[float | None] = mapped_column(Float, comment="热吸入选定值 Nm³/h")
    thermal_outbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="热呼出 F36 Nm³/h")
    thermal_outbreathing_table_m3_h: Mapped[float | None] = mapped_column(Float, comment="热呼出表值 Nm³/h")
    thermal_outbreathing_selected_m3_h: Mapped[float | None] = mapped_column(Float, comment="热呼出选定值 Nm³/h")
    total_normal_inbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="总正常吸入 Nm³/h")
    total_normal_outbreathing_m3_h: Mapped[float | None] = mapped_column(Float, comment="总正常呼出 Nm³/h")
    total_normal_venting_m3_h: Mapped[float | None] = mapped_column(Float, comment="总正常通风 Nm³/h")
    total_normal_venting_basis: Mapped[str | None] = mapped_column(String(20), comment="通风控制侧")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_api2000_normal_venting_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_api2000_normal_venting_results_tag_per_project",
        ),
    )


class Api2000WettedAreaResult(TaggedRecordMixin, RecordMixin, Base):
    """API 2000 润湿面积结果（api2000_wetted_area_results 表，批 A）。"""

    __tablename__ = "api2000_wetted_area_results"
    api2000_wetted_area_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="API2000_WETTED_AREA",
        comment="计算类型（API2000_WETTED_AREA）",
    )
    # 入参
    tank_type: Mapped[str | None] = mapped_column(String(20), comment="储罐型式")
    diameter_mm: Mapped[float | None] = mapped_column(Float, comment="直径 mm")
    shell_length_mm: Mapped[float | None] = mapped_column(Float, comment="筒体长度 mm")
    elevation_mm: Mapped[float | None] = mapped_column(Float, comment="离地高度 mm")
    head_type: Mapped[str | None] = mapped_column(String(20), comment="封头型式")
    base_exposed_pct: Mapped[float | None] = mapped_column(Float, comment="底面暴露比例 %")
    # 结果
    wetted_area_m2: Mapped[float | None] = mapped_column(Float, comment="润湿面积 m²")
    shell_wetted_area_m2: Mapped[float | None] = mapped_column(Float, comment="筒体润湿面积 m²")
    head_wetted_area_m2: Mapped[float | None] = mapped_column(Float, comment="端头润湿面积 m²")
    wetted_to_9140_m2: Mapped[float | None] = mapped_column(Float, comment="9140 mm 高度内面积 m²")
    total_75pct_m2: Mapped[float | None] = mapped_column(Float, comment="75% 总表面积 m²")
    sphere_55pct_m2: Mapped[float | None] = mapped_column(Float, comment="球 55% 表面积 m²")
    method: Mapped[str | None] = mapped_column(String(64), comment="取值方法")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_api2000_wetted_area_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_api2000_wetted_area_results_tag_per_project",
        ),
    )


class Api2000EmergencyResult(TaggedRecordMixin, RecordMixin, Base):
    """API 2000 紧急泄放结果（api2000_emergency_results 表，批 A）。

    wetted_area 块可选：提供时走 024 润湿面积组合，否则用手填 wetted_area_m2。
    """

    __tablename__ = "api2000_emergency_results"
    api2000_emergency_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="API2000_EMERGENCY",
        comment="计算类型（API2000_EMERGENCY）",
    )
    # 入参：024 润湿面积块（可选）
    tank_type: Mapped[str | None] = mapped_column(String(20), comment="储罐型式")
    diameter_mm: Mapped[float | None] = mapped_column(Float, comment="直径 mm")
    shell_length_mm: Mapped[float | None] = mapped_column(Float, comment="筒体长度 mm")
    elevation_mm: Mapped[float | None] = mapped_column(Float, comment="离地高度 mm")
    head_type: Mapped[str | None] = mapped_column(String(20), comment="封头型式")
    base_exposed_pct: Mapped[float | None] = mapped_column(Float, comment="底面暴露比例 %")
    # 入参：泄放工况
    tank_volume_m3: Mapped[float | None] = mapped_column(Float, comment="储罐体积 m³")
    relief_wetted_area_m2: Mapped[float | None] = mapped_column(Float, comment="手填润湿面积 m²")
    design_pressure_kpa: Mapped[float | None] = mapped_column(Float, comment="设计压力 kPa")
    vacuum_pressure_kpa: Mapped[float | None] = mapped_column(Float, comment="真空压力 kPa")
    fire_heat_input_w: Mapped[float | None] = mapped_column(Float, comment="火灾热输入 W")
    environment_factor: Mapped[float | None] = mapped_column(Float, comment="环境因子 F")
    scenario: Mapped[str | None] = mapped_column(String(20), comment="工况")
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="双单位输出")
    latent_heat_kj_kg: Mapped[float | None] = mapped_column(Float, comment="汽化潜热 kJ/kg")
    relieving_temp_c: Mapped[float | None] = mapped_column(Float, comment="泄放温度 °C")
    molecular_weight_g_mol: Mapped[float | None] = mapped_column(Float, comment="分子量 g/mol")
    # 结果：润湿面积块（未提供时为空）
    wetted_area_m2: Mapped[float | None] = mapped_column(Float, comment="024 润湿面积 m²")
    shell_wetted_area_m2: Mapped[float | None] = mapped_column(Float, comment="筒体润湿面积 m²")
    head_wetted_area_m2: Mapped[float | None] = mapped_column(Float, comment="端头润湿面积 m²")
    wetted_to_9140_m2: Mapped[float | None] = mapped_column(Float, comment="9140 mm 高度内面积 m²")
    total_75pct_m2: Mapped[float | None] = mapped_column(Float, comment="75% 总表面积 m²")
    sphere_55pct_m2: Mapped[float | None] = mapped_column(Float, comment="球 55% 表面积 m²")
    wetted_area_method: Mapped[str | None] = mapped_column(String(64), comment="润湿面积取值方法")
    wetted_area_formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="润湿面积公式溯源")
    # 结果：泄放
    required_relief_rate_w: Mapped[float | None] = mapped_column(Float, comment="所需泄放热输入率 W")
    required_relief_rate_m3_h: Mapped[float | None] = mapped_column(Float, comment="legacy 泄放量 m³/h")
    air_equivalent_nm3_h: Mapped[float | None] = mapped_column(Float, comment="空气当量 Nm³/h")
    scenario_used: Mapped[str | None] = mapped_column(String(20), comment="实际工况")
    formula_used: Mapped[str | None] = mapped_column(String(200), comment="公式描述")
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="imperial 双单位输出")
    relief_formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="泄放公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_api2000_emergency_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_api2000_emergency_results_tag_per_project",
        ),
    )


class As1210OverpressureResult(TaggedRecordMixin, RecordMixin, Base):
    """AS 1210 超压聚合结果（as1210_overpressure_results 表，批 A）。

    relief_* 与 fire_case_* 列并存 + capacity_basis / selected_capacity_kg_s。
    """

    __tablename__ = "as1210_overpressure_results"
    as1210_overpressure_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="AS1210_OVERPRESSURE",
        comment="计算类型（AS1210_OVERPRESSURE）",
    )
    # 入参：AS 1210 sizing
    relief_mawp_kpa: Mapped[float | None] = mapped_column(Float, comment="MAWP kPa")
    relief_tube_rupture_mass_kg_s: Mapped[float | None] = mapped_column(Float, comment="管破裂质量流量 kg/s")
    relief_control_valve_failure_mode: Mapped[str | None] = mapped_column(String(20), comment="控制阀失效模式")
    relief_fire_case_wetted_area_m2: Mapped[float | None] = mapped_column(Float, comment="火灾润湿面积 m²")
    relief_as1210_pressure_factor: Mapped[float | None] = mapped_column(Float, comment="AS 1210 压力因子")
    relief_scenario: Mapped[str | None] = mapped_column(String(30), comment="AS 1210 工况")
    relief_environment_factor: Mapped[float | None] = mapped_column(Float, comment="环境因子 F")
    relief_delta_h_vap_kj_kg: Mapped[float | None] = mapped_column(Float, comment="汽化潜热 kJ/kg")
    relief_use_xls_convention: Mapped[bool | None] = mapped_column(Boolean, comment="XLS 口径 208/2260")
    relief_fire_case_coefficient: Mapped[float | None] = mapped_column(Float, comment="火灾热输入系数")
    relief_fire_case_exponent: Mapped[float | None] = mapped_column(Float, comment="火灾热输入指数")
    relief_fire_case_standard: Mapped[str | None] = mapped_column(String(20), comment="火灾标准")
    relief_imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="双单位输出")
    # 入参：火灾工况
    fire_wetted_area_m2: Mapped[float | None] = mapped_column(Float, comment="火灾润湿面积 m²")
    fire_latent_heat_kj_kg: Mapped[float | None] = mapped_column(Float, comment="汽化潜热 kJ/kg")
    fire_environment_factor_F: Mapped[float | None] = mapped_column(Float, comment="环境因子 F")
    fire_case_standard: Mapped[str | None] = mapped_column(String(20), comment="火灾标准")
    fire_m_gas_stored_kg: Mapped[float | None] = mapped_column(Float, comment="气体储罐质量 kg")
    fire_c_w_kj_per_m3_k: Mapped[float | None] = mapped_column(Float, comment="壁面体积热容 kJ/(m³·K)")
    fire_t_wall_m: Mapped[float | None] = mapped_column(Float, comment="壁厚 m")
    fire_t_o_k: Mapped[float | None] = mapped_column(Float, comment="设计温度 K")
    fire_t_r_k: Mapped[float | None] = mapped_column(Float, comment="泄放温度 K")
    fire_m_p_prime_kg_s: Mapped[float | None] = mapped_column(Float, comment="其他泄放流量 kg/s")
    # 结果：AS 1210 sizing
    relief_required_set_pressure_kpa: Mapped[float | None] = mapped_column(Float, comment="设定压力 kPa")
    relief_required_relief_capacity_kg_s: Mapped[float | None] = mapped_column(Float, comment="所需泄放容量 kg/s")
    relief_as_standard: Mapped[str | None] = mapped_column(String(64), comment="适用标准条款")
    relief_pressure_factor: Mapped[float | None] = mapped_column(Float, comment="实际压力因子")
    relief_imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="imperial 双单位输出")
    relief_formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="sizing 公式溯源")
    # 结果：火灾工况
    fire_case_required_mass_flow_kg_s: Mapped[float | None] = mapped_column(Float, comment="火况所需质量流量 kg/s")
    fire_case_formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="火况公式溯源")
    # 汇总
    capacity_basis: Mapped[str | None] = mapped_column(String(20), comment="用户选择：relief_sizing/fire_case/max")
    selected_capacity_kg_s: Mapped[float | None] = mapped_column(Float, comment="所选泄放容量 kg/s")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_as1210_overpressure_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_as1210_overpressure_results_tag_per_project",
        ),
    )


class LineSizingResult(TaggedRecordMixin, RecordMixin, Base):
    """单相管线尺寸/压降结果（line_sizing_results 表，批 B）。"""

    __tablename__ = "line_sizing_results"
    line_sizing_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_LINE_SIZING",
        comment="计算类型（PIPE_LINE_SIZING）",
    )
    # 入参
    fluid_phase: Mapped[str | None] = mapped_column(String(10), comment="流体相态")
    input_inlet_pressure_kpa: Mapped[float | None] = mapped_column(Float, comment="入参：入口压力 kPaa")
    viscosity_cp: Mapped[float | None] = mapped_column(Float, comment="入参：粘度 cP")
    inlet_temperature_c: Mapped[float | None] = mapped_column(Float, comment="入参：入口温度 °C")
    input_inner_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="入参：内径 mm")
    nominal_size_mm: Mapped[float | None] = mapped_column(Float, comment="入参：DN mm")
    nominal_size_in: Mapped[str | None] = mapped_column(String(20), comment="入参：NPS in")
    schedule: Mapped[str | None] = mapped_column(String(20), comment="入参：壁厚系列")
    roughness_m: Mapped[float | None] = mapped_column(Float, comment="入参：粗糙度 m")
    pipe_material: Mapped[str | None] = mapped_column(String(30), comment="入参：管材")
    input_mass_flow_kg_h: Mapped[float | None] = mapped_column(Float, comment="入参：质量流量 kg/h")
    input_volumetric_flow_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：体积流量 m³/h")
    input_density_kg_m3: Mapped[float | None] = mapped_column(Float, comment="入参：密度 kg/m³")
    molecular_weight: Mapped[float | None] = mapped_column(Float, comment="入参：分子量")
    compressibility: Mapped[float | None] = mapped_column(Float, comment="入参：压缩因子")
    gas_k: Mapped[float | None] = mapped_column(Float, comment="入参：绝热指数")
    design_margin_pct: Mapped[float | None] = mapped_column(Float, comment="入参：设计裕量 %")
    elevation_change_m: Mapped[float | None] = mapped_column(Float, comment="入参：标高变化 m")
    fittings: Mapped[list | None] = mapped_column(JSONB, comment="入参：管件列表")
    fittings_method: Mapped[str | None] = mapped_column(String(20), comment="入参：管件方法")
    pressure_drop_items_kpa: Mapped[list | None] = mapped_column(JSONB, comment="入参：自定义压降")
    erosional_c_factor: Mapped[float | None] = mapped_column(Float, comment="入参：冲蚀常数 C")
    linked_to_previous: Mapped[bool | None] = mapped_column(Boolean, comment="入参：是否接上一条")
    # 结果
    inner_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="内径 mm")
    outer_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="外径 mm")
    wall_thickness_mm: Mapped[float | None] = mapped_column(Float, comment="壁厚 mm")
    density_kg_m3: Mapped[float | None] = mapped_column(Float, comment="密度 kg/m³")
    outlet_density_kg_m3: Mapped[float | None] = mapped_column(Float, comment="出口密度 kg/m³")
    mass_flow_kg_h: Mapped[float | None] = mapped_column(Float, comment="质量流量 kg/h")
    volumetric_flow_m3_h: Mapped[float | None] = mapped_column(Float, comment="体积流量 m³/h")
    outlet_volumetric_flow_m3_h: Mapped[float | None] = mapped_column(Float, comment="出口体积流量 m³/h")
    reynolds: Mapped[float | None] = mapped_column(Float, comment="雷诺数")
    friction_factor: Mapped[float | None] = mapped_column(Float, comment="摩擦系数")
    flow_regime: Mapped[str | None] = mapped_column(String(30), comment="流态")
    confidence: Mapped[str | None] = mapped_column(String(30), comment="置信度")
    inlet_velocity_m_s: Mapped[float | None] = mapped_column(Float, comment="入口流速 m/s")
    outlet_velocity_m_s: Mapped[float | None] = mapped_column(Float, comment="出口流速 m/s")
    pressure_drop_kpa_per_100m: Mapped[float | None] = mapped_column(Float, comment="压降梯度 kPa/100m")
    design_pressure_drop_kpa_per_100m: Mapped[float | None] = mapped_column(Float, comment="设计压降梯度 kPa/100m")
    straight_length_m: Mapped[float | None] = mapped_column(Float, comment="直管长度 m")
    fittings_equivalent_length_m: Mapped[float | None] = mapped_column(Float, comment="管件当量长度 m")
    total_equivalent_length_m: Mapped[float | None] = mapped_column(Float, comment="总当量长度 m")
    friction_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="摩擦压降 kPa")
    design_friction_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="设计摩擦压降 kPa")
    static_head_dp_kpa: Mapped[float | None] = mapped_column(Float, comment="静压头 kPa")
    custom_pressure_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="自定义压降 kPa")
    design_total_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="设计总压降 kPa")
    inlet_pressure_kpa: Mapped[float | None] = mapped_column(Float, comment="入口压力 kPa")
    outlet_pressure_kpa: Mapped[float | None] = mapped_column(Float, comment="出口压力 kPa")
    cumulative_design_total_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="累计设计总压降 kPa")
    pressure_drop_pct_of_inlet: Mapped[float | None] = mapped_column(Float, comment="压降占入口压力 %")
    noise_velocity_limit_m_s: Mapped[float | None] = mapped_column(Float, comment="噪声限 m/s")
    sonic_velocity_m_s: Mapped[float | None] = mapped_column(Float, comment="声速 m/s")
    erosional_velocity_limit_m_s: Mapped[float | None] = mapped_column(Float, comment="冲蚀限 m/s")
    warnings: Mapped[list | None] = mapped_column(JSONB, comment="警告列表")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_line_sizing_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_line_sizing_results_tag_per_project",
        ),
    )


class LinkedLineSizingResult(TaggedRecordMixin, RecordMixin, Base):
    """串联管线逐行结果（linked_line_sizing_results 表，批 B）。

    chain_tag = 用户输入位号（链分组）；tag_number = chain_tag + "-01"/"-02"…
    """

    __tablename__ = "linked_line_sizing_results"
    linked_line_sizing_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_LINKED_LINES",
        comment="计算类型（PIPE_LINKED_LINES）",
    )
    chain_tag: Mapped[str] = mapped_column(String(50), nullable=False, comment="链分组位号")
    chain_index: Mapped[int] = mapped_column(Integer, nullable=False, comment="链内序号（0 起）")
    # 入参
    fluid_phase: Mapped[str | None] = mapped_column(String(10), comment="流体相态")
    input_inlet_pressure_kpa: Mapped[float | None] = mapped_column(Float, comment="入参：入口压力 kPaa")
    viscosity_cp: Mapped[float | None] = mapped_column(Float, comment="入参：粘度 cP")
    inlet_temperature_c: Mapped[float | None] = mapped_column(Float, comment="入参：入口温度 °C")
    input_inner_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="入参：内径 mm")
    nominal_size_mm: Mapped[float | None] = mapped_column(Float, comment="入参：DN mm")
    nominal_size_in: Mapped[str | None] = mapped_column(String(20), comment="入参：NPS in")
    schedule: Mapped[str | None] = mapped_column(String(20), comment="入参：壁厚系列")
    roughness_m: Mapped[float | None] = mapped_column(Float, comment="入参：粗糙度 m")
    pipe_material: Mapped[str | None] = mapped_column(String(30), comment="入参：管材")
    input_mass_flow_kg_h: Mapped[float | None] = mapped_column(Float, comment="入参：质量流量 kg/h")
    input_volumetric_flow_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：体积流量 m³/h")
    input_density_kg_m3: Mapped[float | None] = mapped_column(Float, comment="入参：密度 kg/m³")
    molecular_weight: Mapped[float | None] = mapped_column(Float, comment="入参：分子量")
    compressibility: Mapped[float | None] = mapped_column(Float, comment="入参：压缩因子")
    gas_k: Mapped[float | None] = mapped_column(Float, comment="入参：绝热指数")
    design_margin_pct: Mapped[float | None] = mapped_column(Float, comment="入参：设计裕量 %")
    elevation_change_m: Mapped[float | None] = mapped_column(Float, comment="入参：标高变化 m")
    fittings: Mapped[list | None] = mapped_column(JSONB, comment="入参：管件列表")
    fittings_method: Mapped[str | None] = mapped_column(String(20), comment="入参：管件方法")
    pressure_drop_items_kpa: Mapped[list | None] = mapped_column(JSONB, comment="入参：自定义压降")
    erosional_c_factor: Mapped[float | None] = mapped_column(Float, comment="入参：冲蚀常数 C")
    linked_to_previous: Mapped[bool | None] = mapped_column(Boolean, comment="入参：是否接上一条")
    # 结果
    inner_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="内径 mm")
    outer_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="外径 mm")
    wall_thickness_mm: Mapped[float | None] = mapped_column(Float, comment="壁厚 mm")
    density_kg_m3: Mapped[float | None] = mapped_column(Float, comment="密度 kg/m³")
    outlet_density_kg_m3: Mapped[float | None] = mapped_column(Float, comment="出口密度 kg/m³")
    mass_flow_kg_h: Mapped[float | None] = mapped_column(Float, comment="质量流量 kg/h")
    volumetric_flow_m3_h: Mapped[float | None] = mapped_column(Float, comment="体积流量 m³/h")
    outlet_volumetric_flow_m3_h: Mapped[float | None] = mapped_column(Float, comment="出口体积流量 m³/h")
    reynolds: Mapped[float | None] = mapped_column(Float, comment="雷诺数")
    friction_factor: Mapped[float | None] = mapped_column(Float, comment="摩擦系数")
    flow_regime: Mapped[str | None] = mapped_column(String(30), comment="流态")
    confidence: Mapped[str | None] = mapped_column(String(30), comment="置信度")
    inlet_velocity_m_s: Mapped[float | None] = mapped_column(Float, comment="入口流速 m/s")
    outlet_velocity_m_s: Mapped[float | None] = mapped_column(Float, comment="出口流速 m/s")
    pressure_drop_kpa_per_100m: Mapped[float | None] = mapped_column(Float, comment="压降梯度 kPa/100m")
    design_pressure_drop_kpa_per_100m: Mapped[float | None] = mapped_column(Float, comment="设计压降梯度 kPa/100m")
    straight_length_m: Mapped[float | None] = mapped_column(Float, comment="直管长度 m")
    fittings_equivalent_length_m: Mapped[float | None] = mapped_column(Float, comment="管件当量长度 m")
    total_equivalent_length_m: Mapped[float | None] = mapped_column(Float, comment="总当量长度 m")
    friction_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="摩擦压降 kPa")
    design_friction_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="设计摩擦压降 kPa")
    static_head_dp_kpa: Mapped[float | None] = mapped_column(Float, comment="静压头 kPa")
    custom_pressure_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="自定义压降 kPa")
    design_total_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="设计总压降 kPa")
    inlet_pressure_kpa: Mapped[float | None] = mapped_column(Float, comment="入口压力 kPa")
    outlet_pressure_kpa: Mapped[float | None] = mapped_column(Float, comment="出口压力 kPa")
    cumulative_design_total_drop_kpa: Mapped[float | None] = mapped_column(Float, comment="累计设计总压降 kPa")
    pressure_drop_pct_of_inlet: Mapped[float | None] = mapped_column(Float, comment="压降占入口压力 %")
    noise_velocity_limit_m_s: Mapped[float | None] = mapped_column(Float, comment="噪声限 m/s")
    sonic_velocity_m_s: Mapped[float | None] = mapped_column(Float, comment="声速 m/s")
    erosional_velocity_limit_m_s: Mapped[float | None] = mapped_column(Float, comment="冲蚀限 m/s")
    warnings: Mapped[list | None] = mapped_column(JSONB, comment="警告列表")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_linked_line_sizing_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_linked_line_sizing_results_tag_per_project",
        ),
    )


class EatonHoldupResult(TaggedRecordMixin, RecordMixin, Base):
    """Eaton (1967) 湿气管线持液率结果（eaton_holdup_results 表，批 B）。"""

    __tablename__ = "eaton_holdup_results"
    eaton_holdup_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_EATON_HOLDUP",
        comment="计算类型（PIPE_EATON_HOLDUP）",
    )
    # 入参
    pipe_diameter_m: Mapped[float | None] = mapped_column(Float, comment="入参：管内径 m")
    pressure_kpa_abs: Mapped[float | None] = mapped_column(Float, comment="入参：运行压力 kPa(a)")
    base_pressure_kpa_abs: Mapped[float | None] = mapped_column(Float, comment="入参：基准压力 kPa(a)")
    gas_flow_m3_s: Mapped[float | None] = mapped_column(Float, comment="入参：气相流量 m³/s")
    liquid_flow_m3_s: Mapped[float | None] = mapped_column(Float, comment="入参：液相流量 m³/s")
    liquid_viscosity_pa_s: Mapped[float | None] = mapped_column(Float, comment="入参：液相粘度 Pa·s")
    liquid_density_kg_m3: Mapped[float | None] = mapped_column(Float, comment="入参：液相密度 kg/m³")
    surface_tension_n_m: Mapped[float | None] = mapped_column(Float, comment="入参：表面张力 N/m")
    pipe_length_m: Mapped[float | None] = mapped_column(Float, comment="入参：管长 m")
    # 结果
    v_sg_m_s: Mapped[float | None] = mapped_column(Float, comment="气相表观速度 m/s")
    v_sl_m_s: Mapped[float | None] = mapped_column(Float, comment="液相表观速度 m/s")
    v_sg_ft_s: Mapped[float | None] = mapped_column(Float, comment="气相表观速度 ft/s")
    v_sl_ft_s: Mapped[float | None] = mapped_column(Float, comment="液相表观速度 ft/s")
    n_lv: Mapped[float | None] = mapped_column(Float, comment="液相速度数 N_LV")
    n_gv: Mapped[float | None] = mapped_column(Float, comment="气相速度数 N_GV")
    n_d: Mapped[float | None] = mapped_column(Float, comment="管径数 N_D")
    n_l: Mapped[float | None] = mapped_column(Float, comment="液相粘度数 N_L")
    n_e: Mapped[float | None] = mapped_column(Float, comment="Eaton 数 N_E")
    liquid_holdup_fraction: Mapped[float | None] = mapped_column(Float, comment="持液率")
    holdup_volume_m3: Mapped[float | None] = mapped_column(Float, comment="持液体积 m³")
    ne_in_valid_range: Mapped[bool | None] = mapped_column(Boolean, comment="N_E 是否在有效范围")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_eaton_holdup_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_eaton_holdup_results_tag_per_project",
        ),
    )


class CunliffeSlugCatcherResult(TaggedRecordMixin, RecordMixin, Base):
    """Cunliffe (1978) slug catcher 结果（cunliffe_slug_catcher_results 表，批 B）。"""

    __tablename__ = "cunliffe_slug_catcher_results"
    cunliffe_slug_catcher_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_CUNLIFFE_SLUG_CATCHER",
        comment="计算类型（PIPE_CUNLIFFE_SLUG_CATCHER）",
    )
    # 入参
    initial_gas_flow_mm3_d: Mapped[float | None] = mapped_column(Float, comment="入参：初始气量 MMsm³/d")
    final_gas_flow_mm3_d: Mapped[float | None] = mapped_column(Float, comment="入参：最终气量 MMsm³/d")
    initial_liquid_holdup_m3: Mapped[float | None] = mapped_column(Float, comment="入参：初始持液量 m³")
    final_liquid_holdup_m3: Mapped[float | None] = mapped_column(Float, comment="入参：最终持液量 m³")
    initial_condensate_rate_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：初始凝液量 m³/h")
    final_condensate_rate_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：最终凝液量 m³/h")
    initial_water_rate_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：初始水量 m³/h")
    final_water_rate_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：最终水量 m³/h")
    max_liquid_outflow_rate_m3_h: Mapped[float | None] = mapped_column(Float, comment="入参：最大排液量 m³/h")
    # 结果
    initial_gas_flow_mmscf_d: Mapped[float | None] = mapped_column(Float, comment="初始气量 MMscf/d")
    final_gas_flow_mmscf_d: Mapped[float | None] = mapped_column(Float, comment="最终气量 MMscf/d")
    initial_liquid_holdup_bbl: Mapped[float | None] = mapped_column(Float, comment="初始持液量 bbl")
    final_liquid_holdup_bbl: Mapped[float | None] = mapped_column(Float, comment="最终持液量 bbl")
    initial_condensate_rate_bbl_h: Mapped[float | None] = mapped_column(Float, comment="初始凝液量 bbl/h")
    final_condensate_rate_bbl_h: Mapped[float | None] = mapped_column(Float, comment="最终凝液量 bbl/h")
    initial_gor_bbl_mmscf: Mapped[float | None] = mapped_column(Float, comment="初始气油比 bbl/MMscf")
    final_gor_bbl_mmscf: Mapped[float | None] = mapped_column(Float, comment="最终气油比 bbl/MMscf")
    initial_water_rate_bbl_h: Mapped[float | None] = mapped_column(Float, comment="初始水量 bbl/h")
    final_water_rate_bbl_h: Mapped[float | None] = mapped_column(Float, comment="最终水量 bbl/h")
    initial_total_liquid_rate_m3_h: Mapped[float | None] = mapped_column(Float, comment="初始总液量 m³/h")
    final_total_liquid_rate_m3_h: Mapped[float | None] = mapped_column(Float, comment="最终总液量 m³/h")
    initial_total_liquid_rate_bbl_h: Mapped[float | None] = mapped_column(Float, comment="初始总液量 bbl/h")
    final_total_liquid_rate_bbl_h: Mapped[float | None] = mapped_column(Float, comment="最终总液量 bbl/h")
    initial_liquid_residence_time_h: Mapped[float | None] = mapped_column(Float, comment="初始停留时间 h")
    final_liquid_residence_time_h: Mapped[float | None] = mapped_column(Float, comment="最终停留时间 h")
    incremental_liquid_flowrate_m3_h: Mapped[float | None] = mapped_column(Float, comment="增量液量 m³/h")
    incremental_liquid_flowrate_bbl_h: Mapped[float | None] = mapped_column(Float, comment="增量液量 bbl/h")
    transition_period_flowrate_m3_h: Mapped[float | None] = mapped_column(Float, comment="过渡期流量 m³/h")
    transition_period_flowrate_bbl_h: Mapped[float | None] = mapped_column(Float, comment="过渡期流量 bbl/h")
    max_liquid_outflow_rate_bbl_h: Mapped[float | None] = mapped_column(Float, comment="最大排液量 bbl/h")
    liquid_accumulation_m3: Mapped[float | None] = mapped_column(Float, comment="积液量 m³")
    liquid_accumulation_bbl: Mapped[float | None] = mapped_column(Float, comment="积液量 bbl")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_cunliffe_slug_catcher_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_cunliffe_slug_catcher_results_tag_per_project",
        ),
    )


class Api14eErosionResult(TaggedRecordMixin, RecordMixin, Base):
    """API 14E 冲蚀速度结果（api14e_erosion_results 表，批 B）。"""

    __tablename__ = "api14e_erosion_results"
    api14e_erosion_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_API14E_EROSION",
        comment="计算类型（PIPE_API14E_EROSION）",
    )
    # 入参
    rho_mix_kg_m3: Mapped[float | None] = mapped_column(Float, comment="入参：混合密度 kg/m³")
    service_type: Mapped[str | None] = mapped_column(String(30), comment="入参：工况类型")
    c_factor: Mapped[float | None] = mapped_column(Float, comment="入参：C 因子")
    mass_flow_kg_s: Mapped[float | None] = mapped_column(Float, comment="入参：质量流量 kg/s")
    pipe_diameter_m: Mapped[float | None] = mapped_column(Float, comment="入参：管内径 m")
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="入参：英制输出")
    # 结果
    v_e_m_s: Mapped[float | None] = mapped_column(Float, comment="冲蚀速度 m/s")
    actual_v_m_s: Mapped[float | None] = mapped_column(Float, comment="实际流速 m/s")
    is_erosion_safe: Mapped[bool | None] = mapped_column(Boolean, comment="是否安全")
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="英制换算")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_api14e_erosion_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_api14e_erosion_results_tag_per_project",
        ),
    )


class Api14ePressureDropResult(TaggedRecordMixin, RecordMixin, Base):
    """API 14E 两相压降结果（api14e_pressure_drop_results 表，批 B）。"""

    __tablename__ = "api14e_pressure_drop_results"
    api14e_pressure_drop_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_API14E_PRESSURE_DROP",
        comment="计算类型（PIPE_API14E_PRESSURE_DROP）",
    )
    # 入参
    mass_flow_kg_s: Mapped[float | None] = mapped_column(Float, comment="入参：质量流量 kg/s")
    rho_mix_kg_m3: Mapped[float | None] = mapped_column(Float, comment="入参：混合密度 kg/m³")
    pipe_diameter_m: Mapped[float | None] = mapped_column(Float, comment="入参：管内径 m")
    equivalent_length_m: Mapped[float | None] = mapped_column(Float, comment="入参：当量长度 m")
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="入参：英制输出")
    # 结果
    pressure_drop_per_length_kpa_m: Mapped[float | None] = mapped_column(Float, comment="压降梯度 kPa/m")
    pressure_drop_total_kpa: Mapped[float | None] = mapped_column(Float, comment="总压降 kPa")
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="英制换算")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_api14e_pressure_drop_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_api14e_pressure_drop_results_tag_per_project",
        ),
    )


class SalamaVenkateshErosionResult(TaggedRecordMixin, RecordMixin, Base):
    """Salama & Venkatesh 冲蚀速度结果（salama_venkatesh_erosion_results 表，批 B）。"""

    __tablename__ = "salama_venkatesh_erosion_results"
    salama_venkatesh_erosion_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_SALAMA_VENKATESH",
        comment="计算类型（PIPE_SALAMA_VENKATESH）",
    )
    # 入参
    mass_flow_kg_s: Mapped[float | None] = mapped_column(Float, comment="入参：质量流量 kg/s")
    rho_mix_kg_m3: Mapped[float | None] = mapped_column(Float, comment="入参：混合密度 kg/m³")
    pipe_diameter_m: Mapped[float | None] = mapped_column(Float, comment="入参：管内径 m")
    equivalent_length_m: Mapped[float | None] = mapped_column(Float, comment="入参：当量长度 m")
    erosion_rate_mpy: Mapped[float | None] = mapped_column(Float, comment="入参：允许冲蚀速率 mpy")
    material_hardness_kpa: Mapped[float | None] = mapped_column(Float, comment="入参：材料硬度 kPa")
    sand_flow_rate: Mapped[float | None] = mapped_column(Float, comment="入参：砂流量")
    erosive_wear_coefficient: Mapped[float | None] = mapped_column(Float, comment="入参：冲蚀磨损系数")
    impingement_angle_coefficient: Mapped[float | None] = mapped_column(Float, comment="入参：冲击角系数")
    dimensional_correction_factor: Mapped[float | None] = mapped_column(Float, comment="入参：尺寸修正系数")
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="入参：英制输出")
    # 结果
    v_e_m_s: Mapped[float | None] = mapped_column(Float, comment="冲蚀速度 m/s")
    actual_v_m_s: Mapped[float | None] = mapped_column(Float, comment="实际流速 m/s")
    is_erosion_safe: Mapped[bool | None] = mapped_column(Boolean, comment="是否安全")
    pressure_drop_per_length_kpa_m: Mapped[float | None] = mapped_column(Float, comment="压降梯度 kPa/m")
    pressure_drop_total_kpa: Mapped[float | None] = mapped_column(Float, comment="总压降 kPa")
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="英制换算")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_salama_venkatesh_erosion_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_salama_venkatesh_erosion_results_tag_per_project",
        ),
    )


class Api14ePipeSizeResult(TaggedRecordMixin, RecordMixin, Base):
    """API 14E 最小管径结果（api14e_pipe_size_results 表，批 B）。"""

    __tablename__ = "api14e_pipe_size_results"
    api14e_pipe_size_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_API14E_PIPE_SIZE",
        comment="计算类型（PIPE_API14E_PIPE_SIZE）",
    )
    # 入参
    mass_flow_kg_s: Mapped[float | None] = mapped_column(Float, comment="入参：质量流量 kg/s")
    rho_L_kg_m3: Mapped[float | None] = mapped_column(Float, comment="入参：液相密度 kg/m³")
    rho_V_kg_m3: Mapped[float | None] = mapped_column(Float, comment="入参：气相密度 kg/m³")
    void_fraction: Mapped[float | None] = mapped_column(Float, comment="入参：空隙率")
    c_factor: Mapped[float | None] = mapped_column(Float, comment="入参：C 因子")
    surface_tension_n_m: Mapped[float | None] = mapped_column(Float, comment="入参：表面张力 N/m")
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="入参：英制输出")
    # 结果
    d_min_m: Mapped[float | None] = mapped_column(Float, comment="最小管径 m")
    v_e_m_s: Mapped[float | None] = mapped_column(Float, comment="冲蚀速度 m/s")
    v_turner_m_s: Mapped[float | None] = mapped_column(Float, comment="Turner 临界速度 m/s")
    is_liquid_unloading_safe: Mapped[bool | None] = mapped_column(Boolean, comment="是否满足携液")
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="英制换算")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_api14e_pipe_size_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_api14e_pipe_size_results_tag_per_project",
        ),
    )


class Api14ePipeChainResult(TaggedRecordMixin, RecordMixin, Base):
    """API 14E 选径链结果（api14e_pipe_chain_results 表，批 B）。"""

    __tablename__ = "api14e_pipe_chain_results"
    api14e_pipe_chain_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_API14E_PIPE_CHAIN",
        comment="计算类型（PIPE_API14E_PIPE_CHAIN）",
    )
    # 入参
    oil_flow_m3_d: Mapped[float | None] = mapped_column(Float, comment="入参：产油量 m³/d")
    gas_oil_ratio_m3_m3: Mapped[float | None] = mapped_column(Float, comment="入参：气油比 m³/m³")
    oil_specific_gravity: Mapped[float | None] = mapped_column(Float, comment="入参：原油相对密度")
    gas_specific_gravity: Mapped[float | None] = mapped_column(Float, comment="入参：气体相对密度")
    inlet_pressure_barg: Mapped[float | None] = mapped_column(Float, comment="入参：入口压力 barg")
    inlet_temperature_c: Mapped[float | None] = mapped_column(Float, comment="入参：入口温度 °C")
    gas_compressibility: Mapped[float | None] = mapped_column(Float, comment="入参：气体压缩因子")
    c_factor: Mapped[float | None] = mapped_column(Float, comment="入参：C 因子")
    nominal_size_in: Mapped[str | None] = mapped_column(String(20), comment="入参：公称尺寸 in")
    schedule: Mapped[str | None] = mapped_column(String(20), comment="入参：壁厚系列")
    equivalent_length_m: Mapped[float | None] = mapped_column(Float, comment="入参：当量长度 m")
    assumed_mawp_barg: Mapped[float | None] = mapped_column(Float, comment="入参：假定 MAWP barg")
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="入参：英制输出")
    # 结果
    rho_mix_kg_m3: Mapped[float | None] = mapped_column(Float, comment="混合密度 kg/m³")
    v_e_m_s: Mapped[float | None] = mapped_column(Float, comment="冲蚀速度 m/s")
    d_min_mm: Mapped[float | None] = mapped_column(Float, comment="最小管径 mm")
    selected_pipe_table_index: Mapped[int | None] = mapped_column(Integer, comment="选中管表索引")
    selected_nominal_size_in: Mapped[str | None] = mapped_column(String(20), comment="选中公称尺寸 in")
    selected_od_mm: Mapped[float | None] = mapped_column(Float, comment="选中外径 mm")
    selected_wall_thickness_mm: Mapped[float | None] = mapped_column(Float, comment="选中壁厚 mm")
    selected_id_mm: Mapped[float | None] = mapped_column(Float, comment="选中内径 mm")
    selected_schedule: Mapped[str | None] = mapped_column(String(20), comment="选中壁厚系列")
    total_mass_flow_kg_h: Mapped[float | None] = mapped_column(Float, comment="总质量流量 kg/h")
    v_inlet_m_s: Mapped[float | None] = mapped_column(Float, comment="入口流速 m/s")
    v_outlet_m_s: Mapped[float | None] = mapped_column(Float, comment="出口流速 m/s")
    is_erosion_safe: Mapped[bool | None] = mapped_column(Boolean, comment="是否满足冲蚀")
    pressure_drop_per_length_bar_per_m: Mapped[float | None] = mapped_column(Float, comment="压降梯度 bar/m")
    pressure_drop_total_bar: Mapped[float | None] = mapped_column(Float, comment="总压降 bar")
    mawp_barg: Mapped[float | None] = mapped_column(Float, comment="MAWP barg")
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="英制换算")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_api14e_pipe_chain_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_api14e_pipe_chain_results_tag_per_project",
        ),
    )


class BeggsBrillHoldupResult(TaggedRecordMixin, RecordMixin, Base):
    """Beggs-Brill 持液率结果（beggs_brill_holdup_results 表，批 B）。

    flow_pattern 取服务 Literal（SEGREGATED/INTERMITTENT/DISTRIBUTED/TRANSITION），
    与 app.core.enums.FlowPattern（ANNULAR/MIST/…）不是同一枚举 ⇒ 用 String(20)。
    """

    __tablename__ = "beggs_brill_holdup_results"
    beggs_brill_holdup_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_BEGGS_BRILL",
        comment="计算类型（PIPE_BEGGS_BRILL）",
    )
    # 入参
    v_sl_m_s: Mapped[float | None] = mapped_column(Float, comment="入参：液相表观速度 m/s")
    v_sg_m_s: Mapped[float | None] = mapped_column(Float, comment="入参：气相表观速度 m/s")
    pipe_diameter_m: Mapped[float | None] = mapped_column(Float, comment="入参：管内径 m")
    pipe_inclination_deg: Mapped[float | None] = mapped_column(Float, comment="入参：倾角 °")
    rho_L_kg_m3: Mapped[float | None] = mapped_column(Float, comment="入参：液相密度 kg/m³")
    rho_V_kg_m3: Mapped[float | None] = mapped_column(Float, comment="入参：气相密度 kg/m³")
    mu_L_pa_s: Mapped[float | None] = mapped_column(Float, comment="入参：液相粘度 Pa·s")
    mu_V_pa_s: Mapped[float | None] = mapped_column(Float, comment="入参：气相粘度 Pa·s")
    sigma_n_m: Mapped[float | None] = mapped_column(Float, comment="入参：表面张力 N/m")
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="入参：英制输出")
    # 结果
    flow_pattern: Mapped[str | None] = mapped_column(String(20), comment="流型")
    h_l_theta0: Mapped[float | None] = mapped_column(Float, comment="水平管持液率")
    h_l_theta: Mapped[float | None] = mapped_column(Float, comment="倾角修正持液率")
    froude_number: Mapped[float | None] = mapped_column(Float, comment="Froude 数")
    is_beggs_brill_valid: Mapped[bool | None] = mapped_column(Boolean, comment="适用范围校验")
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="英制换算")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_beggs_brill_holdup_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_beggs_brill_holdup_results_tag_per_project",
        ),
    )


class WallThicknessSeamlessResult(TaggedRecordMixin, RecordMixin, Base):
    """ASME B31.3 无缝管壁厚结果（wall_thickness_seamless_results 表，批 B）。"""

    __tablename__ = "wall_thickness_seamless_results"
    wall_thickness_seamless_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_WALL_THICKNESS_SEAMLESS",
        comment="计算类型（PIPE_WALL_THICKNESS_SEAMLESS）",
    )
    # 入参
    P_MPa: Mapped[float | None] = mapped_column(Float, comment="入参：设计压力 MPa")
    D_mm: Mapped[float | None] = mapped_column(Float, comment="入参：管外径 mm")
    S_MPa: Mapped[float | None] = mapped_column(Float, comment="入参：许用应力 MPa")
    E: Mapped[float | None] = mapped_column(Float, comment="入参：质量系数")
    Y: Mapped[float | None] = mapped_column(Float, comment="入参：温度系数")
    c_mm: Mapped[float | None] = mapped_column(Float, comment="入参：腐蚀裕度 mm")
    # 结果
    t_calc_mm: Mapped[float | None] = mapped_column(Float, comment="计算壁厚 mm")
    t_nominal_mm: Mapped[float | None] = mapped_column(Float, comment="公称壁厚 mm")
    schedule: Mapped[str | None] = mapped_column(String(20), comment="圆整标准 Sch")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_wall_thickness_seamless_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_wall_thickness_seamless_results_tag_per_project",
        ),
    )


class WallThicknessWeldedResult(TaggedRecordMixin, RecordMixin, Base):
    """ASME B31.3 焊接管壁厚结果（wall_thickness_welded_results 表，批 B）。"""

    __tablename__ = "wall_thickness_welded_results"
    wall_thickness_welded_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_WALL_THICKNESS_WELDED",
        comment="计算类型（PIPE_WALL_THICKNESS_WELDED）",
    )
    # 入参
    P_MPa: Mapped[float | None] = mapped_column(Float, comment="入参：设计压力 MPa")
    D_mm: Mapped[float | None] = mapped_column(Float, comment="入参：管外径 mm")
    S_MPa: Mapped[float | None] = mapped_column(Float, comment="入参：许用应力 MPa")
    E: Mapped[float | None] = mapped_column(Float, comment="入参：质量系数")
    Y: Mapped[float | None] = mapped_column(Float, comment="入参：温度系数")
    W: Mapped[float | None] = mapped_column(Float, comment="入参：焊缝减弱系数")
    c_mm: Mapped[float | None] = mapped_column(Float, comment="入参：腐蚀裕度 mm")
    # 结果
    t_calc_mm: Mapped[float | None] = mapped_column(Float, comment="计算壁厚 mm")
    t_nominal_mm: Mapped[float | None] = mapped_column(Float, comment="公称壁厚 mm")
    schedule: Mapped[str | None] = mapped_column(String(20), comment="圆整标准 Sch")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_wall_thickness_welded_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_wall_thickness_welded_results_tag_per_project",
        ),
    )


# ---------------------------------------------------------------------------
# 批 C · 其余五个模块（6 张结果表）
# ---------------------------------------------------------------------------


class SurgePressureResult(TaggedRecordMixin, RecordMixin, Base):
    """PIPE_NET 浪涌压力结果（surge_pressure_results 表，批 C）。"""

    __tablename__ = "surge_pressure_results"
    surge_pressure_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PIPE_NET_SURGE_PRESSURE",
        comment="计算类型（PIPE_NET_SURGE_PRESSURE）",
    )
    # 入参
    fluid_density_kg_m3: Mapped[float | None] = mapped_column(
        Float, comment="入参：流体密度 kg/m³"
    )
    fluid_bulk_modulus_pa: Mapped[float | None] = mapped_column(
        Float, comment="入参：体积模量 Pa"
    )
    pipe_diameter_m: Mapped[float | None] = mapped_column(Float, comment="入参：管内径 m")
    flow_velocity_m_s: Mapped[float | None] = mapped_column(Float, comment="入参：流速 m/s")
    valve_close_time_s: Mapped[float | None] = mapped_column(Float, comment="入参：关阀时间 s")
    pipe_length_m: Mapped[float | None] = mapped_column(Float, comment="入参：管长 m")
    wall_thickness_m: Mapped[float | None] = mapped_column(Float, comment="入参：壁厚 m")
    pipe_material: Mapped[str | None] = mapped_column(String(20), comment="入参：管材等级")
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="入参：英制输出")
    config_option: Mapped[int | None] = mapped_column(Integer, comment="入参：锚固配置 1/2/3")
    poisson_ratio: Mapped[float | None] = mapped_column(Float, comment="入参：泊松比")
    # 结果
    wave_speed_m_s: Mapped[float | None] = mapped_column(Float, comment="波速 m/s")
    surge_pressure_pa: Mapped[float | None] = mapped_column(Float, comment="浪涌压力 Pa")
    critical_close_time_s: Mapped[float | None] = mapped_column(
        Float, comment="临界关阀时间 s"
    )
    is_joukowsky_applicable: Mapped[bool | None] = mapped_column(
        Boolean, comment="Joukowsky 适用"
    )
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="英制换算")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    anchor_coefficient_b: Mapped[float | None] = mapped_column(
        Float, comment="锚固系数 B"
    )
    is_thin_walled: Mapped[bool | None] = mapped_column(Boolean, comment="是否薄壁")
    is_slow_closing: Mapped[bool | None] = mapped_column(Boolean, comment="是否缓闭")
    warning: Mapped[str | None] = mapped_column(String(500), comment="警告")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_surge_pressure_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_surge_pressure_results_tag_per_project",
        ),
    )


class ThreePhaseSeparatorResult(TaggedRecordMixin, RecordMixin, Base):
    """三相分离器结果（three_phase_separator_results 表，批 C）。"""

    __tablename__ = "three_phase_separator_results"
    three_phase_separator_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="SEP_THREE_PHASE_SEPARATOR",
        comment="计算类型（SEP_THREE_PHASE_SEPARATOR）",
    )
    # 入参
    vessel_shape: Mapped[str | None] = mapped_column(String(16), comment="入参：容器型式")
    diameter_m: Mapped[float | None] = mapped_column(Float, comment="入参：直径 m")
    length_m: Mapped[float | None] = mapped_column(Float, comment="入参：长度 m")
    head_type: Mapped[str | None] = mapped_column(String(24), comment="入参：封头类型")
    oil_mass_rate_kg_d: Mapped[float | None] = mapped_column(
        Float, comment="入参：油质量流量 kg/d"
    )
    water_mass_rate_kg_d: Mapped[float | None] = mapped_column(
        Float, comment="入参：水质量流量 kg/d"
    )
    gas_mass_rate_kg_d: Mapped[float | None] = mapped_column(
        Float, comment="入参：气质量流量 kg/d"
    )
    oil_density_kg_m3: Mapped[float | None] = mapped_column(
        Float, comment="入参：油密度 kg/m³"
    )
    water_density_kg_m3: Mapped[float | None] = mapped_column(
        Float, comment="入参：水密度 kg/m³"
    )
    gas_density_kg_m3: Mapped[float | None] = mapped_column(
        Float, comment="入参：气密度 kg/m³"
    )
    weir_height_m: Mapped[float | None] = mapped_column(Float, comment="入参：堰高 m")
    oil_water_interface_target_m: Mapped[float | None] = mapped_column(
        Float, comment="入参：油水界面目标 m"
    )
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="入参：英制输出")
    weir_distance_from_outlet_m: Mapped[float | None] = mapped_column(
        Float, comment="入参：堰距出口 m"
    )
    slug_volume_m3: Mapped[float | None] = mapped_column(Float, comment="入参：段塞体积 m³")
    # 结果
    oil_vol_rate_m3_d: Mapped[float | None] = mapped_column(
        Float, comment="油体积流量 m³/d"
    )
    water_vol_rate_m3_d: Mapped[float | None] = mapped_column(
        Float, comment="水体积流量 m³/d"
    )
    gas_vol_rate_m3_d: Mapped[float | None] = mapped_column(
        Float, comment="气体积流量 m³/d"
    )
    oil_water_interface_m: Mapped[float | None] = mapped_column(
        Float, comment="油水界面 m"
    )
    weir_height_required_m: Mapped[float | None] = mapped_column(
        Float, comment="所需堰高 m"
    )
    liquid_residence_time_min: Mapped[float | None] = mapped_column(
        Float, comment="液相停留时间 min"
    )
    gas_residence_time_s: Mapped[float | None] = mapped_column(
        Float, comment="气相停留时间 s"
    )
    is_residence_time_ok: Mapped[bool | None] = mapped_column(
        Boolean, comment="停留时间是否满足"
    )
    total_volume_m3: Mapped[float | None] = mapped_column(Float, comment="总容积 m³")
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="英制换算")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    oil_residence_time_min: Mapped[float | None] = mapped_column(
        Float, comment="油相停留时间 min"
    )
    water_residence_time_min: Mapped[float | None] = mapped_column(
        Float, comment="水相停留时间 min"
    )
    souders_brown_vmax_m_s: Mapped[float | None] = mapped_column(
        Float, comment="Souders-Brown 最大气速 m/s"
    )
    gas_csa_min_m2: Mapped[float | None] = mapped_column(Float, comment="气相最小截面积 m²")
    gas_csa_actual_m2: Mapped[float | None] = mapped_column(
        Float, comment="气相实际截面积 m²"
    )
    gas_flow_warnings: Mapped[list | None] = mapped_column(JSONB, comment="气相流警告")
    nozzle_inlet_min_id_m: Mapped[float | None] = mapped_column(
        Float, comment="入口接管最小内径 m"
    )
    nozzle_vapour_outlet_min_id_m: Mapped[float | None] = mapped_column(
        Float, comment="气相出口接管最小内径 m"
    )
    nozzle_oil_outlet_min_id_m: Mapped[float | None] = mapped_column(
        Float, comment="油出口接管最小内径 m"
    )
    nozzle_water_outlet_min_id_m: Mapped[float | None] = mapped_column(
        Float, comment="水出口接管最小内径 m"
    )
    instrument_spacing: Mapped[list | None] = mapped_column(JSONB, comment="仪表间距表")
    slug_percent_of_control_volume: Mapped[float | None] = mapped_column(
        Float, comment="段塞占控制容积 %"
    )
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_three_phase_separator_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_three_phase_separator_results_tag_per_project",
        ),
    )


class As2360LimitResult(TaggedRecordMixin, RecordMixin, Base):
    """AS 2360.1.1 Limit 结果（as_2360_limit_results 表，批 C）。"""

    __tablename__ = "as_2360_limit_results"
    as_2360_limit_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="CV_AS_2360_LIMIT",
        comment="计算类型（CV_AS_2360_LIMIT）",
    )
    # 入参
    orifice_diameter_m: Mapped[float | None] = mapped_column(
        Float, comment="入参：孔板直径 m"
    )
    inlet_pressure_kpa: Mapped[float | None] = mapped_column(
        Float, comment="入参：入口压力 kPa"
    )
    outlet_pressure_kpa: Mapped[float | None] = mapped_column(
        Float, comment="入参：出口压力 kPa"
    )
    fluid_density_kg_m3: Mapped[float | None] = mapped_column(
        Float, comment="入参：流体密度 kg/m³"
    )
    gas_specific_heat_ratio: Mapped[float | None] = mapped_column(
        Float, comment="入参：绝热指数 k"
    )
    mass_flow_kg_s: Mapped[float | None] = mapped_column(
        Float, comment="入参：质量流量 kg/s"
    )
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="入参：英制输出")
    # 结果
    orifice_diameter_in: Mapped[float | None] = mapped_column(
        Float, comment="孔板直径 in"
    )
    is_limit_applicable: Mapped[bool | None] = mapped_column(
        Boolean, comment="Limit 适用"
    )
    sonic_velocity_m_s: Mapped[float | None] = mapped_column(Float, comment="声速 m/s")
    critical_pressure_ratio: Mapped[float | None] = mapped_column(
        Float, comment="临界压比"
    )
    actual_pressure_ratio: Mapped[float | None] = mapped_column(Float, comment="实际压比")
    is_choked: Mapped[bool | None] = mapped_column(Boolean, comment="是否阻塞流")
    warning_message: Mapped[str | None] = mapped_column(String(500), comment="警告")
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="英制换算")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_as_2360_limit_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_as_2360_limit_results_tag_per_project",
        ),
    )


class As2360SizingResult(TaggedRecordMixin, RecordMixin, Base):
    """AS 2360.1.1 Sizing 结果（as_2360_sizing_results 表，批 C）。"""

    __tablename__ = "as_2360_sizing_results"
    as_2360_sizing_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="CV_AS_2360_SIZING",
        comment="计算类型（CV_AS_2360_SIZING）",
    )
    # 入参
    mass_flow_kg_s: Mapped[float | None] = mapped_column(
        Float, comment="入参：质量流量 kg/s"
    )
    inlet_pressure_kpa: Mapped[float | None] = mapped_column(
        Float, comment="入参：入口压力 kPa"
    )
    differential_pressure_kpa: Mapped[float | None] = mapped_column(
        Float, comment="入参：差压 kPa"
    )
    dynamic_viscosity_pa_s: Mapped[float | None] = mapped_column(
        Float, comment="入参：动力黏度 Pa·s"
    )
    pipe_inside_diameter_m: Mapped[float | None] = mapped_column(
        Float, comment="入参：管道内径 m"
    )
    fluid_density_kg_m3: Mapped[float | None] = mapped_column(
        Float, comment="入参：流体密度 kg/m³"
    )
    gas_specific_heat_ratio: Mapped[float | None] = mapped_column(
        Float, comment="入参：绝热指数 k"
    )
    fluid_type: Mapped[str | None] = mapped_column(String(30), comment="入参：流体类型")
    tapping_type: Mapped[str | None] = mapped_column(String(30), comment="入参：取压方式")
    imperial_units: Mapped[bool | None] = mapped_column(Boolean, comment="入参：英制输出")
    max_iterations: Mapped[int | None] = mapped_column(Integer, comment="入参：最大迭代次数")
    tolerance: Mapped[float | None] = mapped_column(Float, comment="入参：收敛容差")
    # 结果
    beta_ratio: Mapped[float | None] = mapped_column(Float, comment="直径比 β")
    expansion_factor: Mapped[float | None] = mapped_column(Float, comment="膨胀系数 ε")
    reynolds_number: Mapped[float | None] = mapped_column(Float, comment="雷诺数")
    discharge_coefficient: Mapped[float | None] = mapped_column(Float, comment="流出系数 C")
    orifice_diameter_m: Mapped[float | None] = mapped_column(Float, comment="孔板直径 m")
    orifice_diameter_mm: Mapped[float | None] = mapped_column(Float, comment="孔板直径 mm")
    orifice_diameter_in: Mapped[float | None] = mapped_column(Float, comment="孔板直径 in")
    pressure_loss_pa: Mapped[float | None] = mapped_column(Float, comment="压力损失 Pa")
    pressure_loss_kpa: Mapped[float | None] = mapped_column(Float, comment="压力损失 kPa")
    max_velocity_m_s: Mapped[float | None] = mapped_column(Float, comment="最大流速 m/s")
    sonic_velocity_m_s: Mapped[float | None] = mapped_column(Float, comment="声速 m/s")
    pressure_ratio_t: Mapped[float | None] = mapped_column(Float, comment="压比 τ")
    relative_tapping_l1: Mapped[float | None] = mapped_column(Float, comment="相对取压距离 L1")
    relative_tapping_l2: Mapped[float | None] = mapped_column(Float, comment="相对取压距离 L2")
    is_limit_applicable: Mapped[bool | None] = mapped_column(
        Boolean, comment="Limit 适用"
    )
    critical_pressure_ratio: Mapped[float | None] = mapped_column(
        Float, comment="临界压比"
    )
    is_choked: Mapped[bool | None] = mapped_column(Boolean, comment="是否阻塞流")
    limits_checklist: Mapped[dict | None] = mapped_column(JSONB, comment="限值检查清单")
    iterations: Mapped[int | None] = mapped_column(Integer, comment="迭代次数")
    imperial_conversion: Mapped[dict | None] = mapped_column(JSONB, comment="英制换算")
    formula_ref: Mapped[dict | None] = mapped_column(JSONB, comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_as_2360_sizing_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_as_2360_sizing_results_tag_per_project",
        ),
    )


class RestrictionHemResult(TaggedRecordMixin, RecordMixin, Base):
    """限流装置 HEM 结果（restriction_hem_results 表，批 C）。"""

    __tablename__ = "restriction_hem_results"
    restriction_hem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="RESTRICTION_HEM",
        comment="计算类型（RESTRICTION_HEM）",
    )
    # 入参（x_vapor_outlet 同时是入参与透传结果，单列）
    Cd: Mapped[float | None] = mapped_column(Float, comment="入参：流出系数 Cd")
    A_m2: Mapped[float | None] = mapped_column(Float, comment="入参：节流面积 m²")
    dP_pa: Mapped[float | None] = mapped_column(Float, comment="入参：压差 Pa")
    rho_l_kg_m3: Mapped[float | None] = mapped_column(
        Float, comment="入参：液相密度 kg/m³"
    )
    rho_v_kg_m3: Mapped[float | None] = mapped_column(
        Float, comment="入参：气相密度 kg/m³"
    )
    x_vapor_outlet: Mapped[float | None] = mapped_column(
        Float, comment="出口气相分率（入参透传）"
    )
    # 结果
    G_hem_kg_s: Mapped[float | None] = mapped_column(Float, comment="HEM 流量 kg/s")
    rho_hem_kg_m3: Mapped[float | None] = mapped_column(Float, comment="均相密度 kg/m³")
    F_t: Mapped[float | None] = mapped_column(Float, comment="Moody 滑脱因子")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_restriction_hem_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_restriction_hem_results_tag_per_project",
        ),
    )


class TowerCurveResult(TaggedRecordMixin, RecordMixin, Base):
    """冷却塔特性曲线结果（tower_curve_results 表，批 C）。"""

    __tablename__ = "tower_curve_results"
    tower_curve_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    calc_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="COOL_TOWER_TOWER_CURVE",
        comment="计算类型（COOL_TOWER_TOWER_CURVE）",
    )
    # 入参（curve_source 同时是入参与透传结果，单列）
    c: Mapped[float | None] = mapped_column(Float, comment="入参：塔特性系数")
    m: Mapped[float | None] = mapped_column(Float, comment="入参：指数")
    l_g_ratio: Mapped[float | None] = mapped_column(Float, comment="入参：水气比 L/G")
    curve_source: Mapped[str | None] = mapped_column(String(16), comment="曲线来源")
    # 结果
    kav_l: Mapped[float | None] = mapped_column(Float, comment="冷却数 KaV/L")
    formula_ref: Mapped[str | None] = mapped_column(String(100), comment="公式溯源")
    input_json: Mapped[dict | None] = mapped_column(JSONB, comment="入参快照")
    output_json: Mapped[dict | None] = mapped_column(JSONB, comment="出参快照")

    __table_args__ = (
        Index("ix_tower_curve_results_created_at", "created_at"),
        UniqueConstraint(
            "project_id", "tag_number",
            name="uq_tower_curve_results_tag_per_project",
        ),
    )


class AaceClass4Estimate(Base):
    """AACE Class 4 全投资估算 + 风险概率分析结果（aace_class4_estimates 表）。

    项目级估算（非设备 1:1）：保存完整输入快照 + 服务端重算结果；
    ``base_total`` / ``p50_total`` / ``p85_total`` 冗余存列便于列表展示。
    """

    __tablename__ = "aace_class4_estimates"
    estimate_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.project_id"),
        index=True,
        comment="项目 ID（项目隔离键）",
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="RMB")
    exchange_rate: Mapped[float] = mapped_column(Float)
    base_total: Mapped[float] = mapped_column(Numeric(18, 2))
    p50_total: Mapped[float] = mapped_column(Numeric(18, 2))
    p85_total: Mapped[float] = mapped_column(Numeric(18, 2))
    record_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, default="", comment="calc_lineage 收口哈希"
    )
    input_json: Mapped[dict] = mapped_column(JSONB)
    result_json: Mapped[dict] = mapped_column(JSONB)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
