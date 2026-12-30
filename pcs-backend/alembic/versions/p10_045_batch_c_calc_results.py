"""p10_045: create batch C calculation result tables (6 tables).

surge_pressure_results / three_phase_separator_results /
as_2360_limit_results / as_2360_sizing_results /
restriction_hem_results / tower_curve_results.
"""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "p10_045"
down_revision = "p10_044"
branch_labels = None
depends_on = None

JSONB = postgresql.JSONB(astext_type=sa.Text())

_recordsignstatus_enum = postgresql.ENUM(
    "DRAFT", "IN_APPROVAL", "CHECKED", "CHECK_REJECTED", "STALE",
    "CHANGE_PENDING", "CHANGED", "REVERSAL_PENDING", "OBSOLETE",
    name="recordsignstatus",
    create_type=False,
)

_F = sa.Float()
_B = sa.Boolean()
_I = sa.Integer
_S = sa.String


def _create_table(table_name: str, pk_col: str, calc_type: str, columns: list[sa.Column]) -> None:
    op.create_table(
        table_name,
        sa.Column(pk_col, sa.Uuid(), nullable=False),
        sa.Column("calc_type", sa.String(length=32), nullable=False, comment="计算类型"),
        *columns,
        sa.Column("input_json", JSONB, nullable=True, comment="入参快照"),
        sa.Column("output_json", JSONB, nullable=True, comment="出参快照"),
        # === TaggedRecordMixin ===
        sa.Column("tag_number", sa.String(length=50), nullable=False),
        # === RecordMixin ===
        sa.Column(
            "sign_status", _recordsignstatus_enum, nullable=False,
            server_default=sa.text("'DRAFT'::recordsignstatus"),
            comment="记录门禁 9 态（SUP-007 §3.1）",
        ),
        sa.Column("record_hash", sa.String(length=64), nullable=False),
        sa.Column("approval_step", sa.Integer(), nullable=True),
        sa.Column("approval_depth", sa.Integer(), nullable=False),
        sa.Column("approval_role", sa.String(length=30), nullable=True),
        sa.Column("approval_chain_snapshot", JSONB, nullable=True),
        sa.Column("locked_by_deliverable", sa.Boolean(), nullable=False),
        sa.Column("change_pending_since", sa.DateTime(timezone=True), nullable=True),
        sa.Column("change_resolved_by", sa.String(length=64), nullable=True),
        sa.Column("change_resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("change_abandoned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("change_abandoned_reason", sa.String(length=500), nullable=True),
        sa.Column("obsoleted_reason", sa.String(length=200), nullable=True),
        sa.Column("obsoleted_by", sa.Uuid(), nullable=True),
        sa.Column("obsoleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("obsoleted_via_deliverable_id", sa.Uuid(), nullable=True),
        sa.Column("reversal_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reversal_requested_by", sa.Uuid(), nullable=True),
        sa.Column("reversal_reason", sa.String(length=500), nullable=True),
        sa.Column("reversal_approved_by", sa.Uuid(), nullable=True),
        sa.Column("reversal_approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stale_resolution_path", sa.String(length=30), nullable=True),
        sa.Column("hash_changed", sa.Boolean(), nullable=True,
                  server_default=sa.text("FALSE")),
        sa.Column("changed_fields", JSONB, nullable=True),
        # === declared_attr FK 列 ===
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        # === TimestampMixin ===
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.project_id"],
            name=f"fk_{table_name}_project_id_projects",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.workspace_id"],
            name=f"fk_{table_name}_workspace_id_workspaces",
        ),
        sa.PrimaryKeyConstraint(pk_col, name=f"pk_{table_name}"),
        sa.UniqueConstraint(
            "project_id", "tag_number",
            name=f"uq_{table_name}_tag_per_project",
        ),
    )
    op.create_index(f"ix_{table_name}_project_id", table_name, ["project_id"], if_not_exists=True)
    op.create_index(f"ix_{table_name}_workspace_id", table_name, ["workspace_id"], if_not_exists=True)
    op.create_index(f"ix_{table_name}_sign_status", table_name, ["sign_status"], if_not_exists=True)
    op.create_index(f"ix_{table_name}_created_at", table_name, ["created_at"], if_not_exists=True)


def _drop_table(name: str) -> None:
    for suffix in ("created_at", "sign_status", "workspace_id", "project_id"):
        op.drop_index(f"ix_{name}_{suffix}", table_name=name, if_exists=True)
    op.drop_table(name, if_exists=True)


def _surge_cols() -> list[sa.Column]:
    return [
        sa.Column("fluid_density_kg_m3", _F, nullable=True, comment="入参：流体密度 kg/m³"),
        sa.Column("fluid_bulk_modulus_pa", _F, nullable=True, comment="入参：体积模量 Pa"),
        sa.Column("pipe_diameter_m", _F, nullable=True, comment="入参：管内径 m"),
        sa.Column("flow_velocity_m_s", _F, nullable=True, comment="入参：流速 m/s"),
        sa.Column("valve_close_time_s", _F, nullable=True, comment="入参：关阀时间 s"),
        sa.Column("pipe_length_m", _F, nullable=True, comment="入参：管长 m"),
        sa.Column("wall_thickness_m", _F, nullable=True, comment="入参：壁厚 m"),
        sa.Column("pipe_material", _S(length=20), nullable=True, comment="入参：管材等级"),
        sa.Column("imperial_units", _B, nullable=True, comment="入参：英制输出"),
        sa.Column("config_option", _I(), nullable=True, comment="入参：锚固配置 1/2/3"),
        sa.Column("poisson_ratio", _F, nullable=True, comment="入参：泊松比"),
        sa.Column("wave_speed_m_s", _F, nullable=True, comment="波速 m/s"),
        sa.Column("surge_pressure_pa", _F, nullable=True, comment="浪涌压力 Pa"),
        sa.Column("critical_close_time_s", _F, nullable=True, comment="临界关阀时间 s"),
        sa.Column("is_joukowsky_applicable", _B, nullable=True, comment="Joukowsky 适用"),
        sa.Column("imperial_conversion", JSONB, nullable=True, comment="英制换算"),
        sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
        sa.Column("anchor_coefficient_b", _F, nullable=True, comment="锚固系数 B"),
        sa.Column("is_thin_walled", _B, nullable=True, comment="是否薄壁"),
        sa.Column("is_slow_closing", _B, nullable=True, comment="是否缓闭"),
        sa.Column("warning", _S(length=500), nullable=True, comment="警告"),
    ]


def _three_phase_cols() -> list[sa.Column]:
    return [
        sa.Column("vessel_shape", _S(length=16), nullable=True, comment="入参：容器型式"),
        sa.Column("diameter_m", _F, nullable=True, comment="入参：直径 m"),
        sa.Column("length_m", _F, nullable=True, comment="入参：长度 m"),
        sa.Column("head_type", _S(length=24), nullable=True, comment="入参：封头类型"),
        sa.Column("oil_mass_rate_kg_d", _F, nullable=True, comment="入参：油质量流量 kg/d"),
        sa.Column("water_mass_rate_kg_d", _F, nullable=True, comment="入参：水质量流量 kg/d"),
        sa.Column("gas_mass_rate_kg_d", _F, nullable=True, comment="入参：气质量流量 kg/d"),
        sa.Column("oil_density_kg_m3", _F, nullable=True, comment="入参：油密度 kg/m³"),
        sa.Column("water_density_kg_m3", _F, nullable=True, comment="入参：水密度 kg/m³"),
        sa.Column("gas_density_kg_m3", _F, nullable=True, comment="入参：气密度 kg/m³"),
        sa.Column("weir_height_m", _F, nullable=True, comment="入参：堰高 m"),
        sa.Column("oil_water_interface_target_m", _F, nullable=True, comment="入参：油水界面目标 m"),
        sa.Column("imperial_units", _B, nullable=True, comment="入参：英制输出"),
        sa.Column("weir_distance_from_outlet_m", _F, nullable=True, comment="入参：堰距出口 m"),
        sa.Column("slug_volume_m3", _F, nullable=True, comment="入参：段塞体积 m³"),
        sa.Column("oil_vol_rate_m3_d", _F, nullable=True, comment="油体积流量 m³/d"),
        sa.Column("water_vol_rate_m3_d", _F, nullable=True, comment="水体积流量 m³/d"),
        sa.Column("gas_vol_rate_m3_d", _F, nullable=True, comment="气体积流量 m³/d"),
        sa.Column("oil_water_interface_m", _F, nullable=True, comment="油水界面 m"),
        sa.Column("weir_height_required_m", _F, nullable=True, comment="所需堰高 m"),
        sa.Column("liquid_residence_time_min", _F, nullable=True, comment="液相停留时间 min"),
        sa.Column("gas_residence_time_s", _F, nullable=True, comment="气相停留时间 s"),
        sa.Column("is_residence_time_ok", _B, nullable=True, comment="停留时间是否满足"),
        sa.Column("total_volume_m3", _F, nullable=True, comment="总容积 m³"),
        sa.Column("imperial_conversion", JSONB, nullable=True, comment="英制换算"),
        sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
        sa.Column("oil_residence_time_min", _F, nullable=True, comment="油相停留时间 min"),
        sa.Column("water_residence_time_min", _F, nullable=True, comment="水相停留时间 min"),
        sa.Column("souders_brown_vmax_m_s", _F, nullable=True, comment="Souders-Brown 最大气速 m/s"),
        sa.Column("gas_csa_min_m2", _F, nullable=True, comment="气相最小截面积 m²"),
        sa.Column("gas_csa_actual_m2", _F, nullable=True, comment="气相实际截面积 m²"),
        sa.Column("gas_flow_warnings", JSONB, nullable=True, comment="气相流警告"),
        sa.Column("nozzle_inlet_min_id_m", _F, nullable=True, comment="入口接管最小内径 m"),
        sa.Column("nozzle_vapour_outlet_min_id_m", _F, nullable=True, comment="气相出口接管最小内径 m"),
        sa.Column("nozzle_oil_outlet_min_id_m", _F, nullable=True, comment="油出口接管最小内径 m"),
        sa.Column("nozzle_water_outlet_min_id_m", _F, nullable=True, comment="水出口接管最小内径 m"),
        sa.Column("instrument_spacing", JSONB, nullable=True, comment="仪表间距表"),
        sa.Column("slug_percent_of_control_volume", _F, nullable=True, comment="段塞占控制容积 %"),
    ]


def _as2360_limit_cols() -> list[sa.Column]:
    return [
        sa.Column("orifice_diameter_m", _F, nullable=True, comment="入参：孔板直径 m"),
        sa.Column("inlet_pressure_kpa", _F, nullable=True, comment="入参：入口压力 kPa"),
        sa.Column("outlet_pressure_kpa", _F, nullable=True, comment="入参：出口压力 kPa"),
        sa.Column("fluid_density_kg_m3", _F, nullable=True, comment="入参：流体密度 kg/m³"),
        sa.Column("gas_specific_heat_ratio", _F, nullable=True, comment="入参：绝热指数 k"),
        sa.Column("mass_flow_kg_s", _F, nullable=True, comment="入参：质量流量 kg/s"),
        sa.Column("imperial_units", _B, nullable=True, comment="入参：英制输出"),
        sa.Column("orifice_diameter_in", _F, nullable=True, comment="孔板直径 in"),
        sa.Column("is_limit_applicable", _B, nullable=True, comment="Limit 适用"),
        sa.Column("sonic_velocity_m_s", _F, nullable=True, comment="声速 m/s"),
        sa.Column("critical_pressure_ratio", _F, nullable=True, comment="临界压比"),
        sa.Column("actual_pressure_ratio", _F, nullable=True, comment="实际压比"),
        sa.Column("is_choked", _B, nullable=True, comment="是否阻塞流"),
        sa.Column("warning_message", _S(length=500), nullable=True, comment="警告"),
        sa.Column("imperial_conversion", JSONB, nullable=True, comment="英制换算"),
        sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
    ]


def _as2360_sizing_cols() -> list[sa.Column]:
    return [
        sa.Column("mass_flow_kg_s", _F, nullable=True, comment="入参：质量流量 kg/s"),
        sa.Column("inlet_pressure_kpa", _F, nullable=True, comment="入参：入口压力 kPa"),
        sa.Column("differential_pressure_kpa", _F, nullable=True, comment="入参：差压 kPa"),
        sa.Column("dynamic_viscosity_pa_s", _F, nullable=True, comment="入参：动力黏度 Pa·s"),
        sa.Column("pipe_inside_diameter_m", _F, nullable=True, comment="入参：管道内径 m"),
        sa.Column("fluid_density_kg_m3", _F, nullable=True, comment="入参：流体密度 kg/m³"),
        sa.Column("gas_specific_heat_ratio", _F, nullable=True, comment="入参：绝热指数 k"),
        sa.Column("fluid_type", _S(length=30), nullable=True, comment="入参：流体类型"),
        sa.Column("tapping_type", _S(length=30), nullable=True, comment="入参：取压方式"),
        sa.Column("imperial_units", _B, nullable=True, comment="入参：英制输出"),
        sa.Column("max_iterations", _I(), nullable=True, comment="入参：最大迭代次数"),
        sa.Column("tolerance", _F, nullable=True, comment="入参：收敛容差"),
        sa.Column("beta_ratio", _F, nullable=True, comment="直径比 β"),
        sa.Column("expansion_factor", _F, nullable=True, comment="膨胀系数 ε"),
        sa.Column("reynolds_number", _F, nullable=True, comment="雷诺数"),
        sa.Column("discharge_coefficient", _F, nullable=True, comment="流出系数 C"),
        sa.Column("orifice_diameter_m", _F, nullable=True, comment="孔板直径 m"),
        sa.Column("orifice_diameter_mm", _F, nullable=True, comment="孔板直径 mm"),
        sa.Column("orifice_diameter_in", _F, nullable=True, comment="孔板直径 in"),
        sa.Column("pressure_loss_pa", _F, nullable=True, comment="压力损失 Pa"),
        sa.Column("pressure_loss_kpa", _F, nullable=True, comment="压力损失 kPa"),
        sa.Column("max_velocity_m_s", _F, nullable=True, comment="最大流速 m/s"),
        sa.Column("sonic_velocity_m_s", _F, nullable=True, comment="声速 m/s"),
        sa.Column("pressure_ratio_t", _F, nullable=True, comment="压比 τ"),
        sa.Column("relative_tapping_l1", _F, nullable=True, comment="相对取压距离 L1"),
        sa.Column("relative_tapping_l2", _F, nullable=True, comment="相对取压距离 L2"),
        sa.Column("is_limit_applicable", _B, nullable=True, comment="Limit 适用"),
        sa.Column("critical_pressure_ratio", _F, nullable=True, comment="临界压比"),
        sa.Column("is_choked", _B, nullable=True, comment="是否阻塞流"),
        sa.Column("limits_checklist", JSONB, nullable=True, comment="限值检查清单"),
        sa.Column("iterations", _I(), nullable=True, comment="迭代次数"),
        sa.Column("imperial_conversion", JSONB, nullable=True, comment="英制换算"),
        sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
    ]


def _restriction_hem_cols() -> list[sa.Column]:
    return [
        sa.Column("Cd", _F, nullable=True, comment="入参：流出系数 Cd"),
        sa.Column("A_m2", _F, nullable=True, comment="入参：节流面积 m²"),
        sa.Column("dP_pa", _F, nullable=True, comment="入参：压差 Pa"),
        sa.Column("rho_l_kg_m3", _F, nullable=True, comment="入参：液相密度 kg/m³"),
        sa.Column("rho_v_kg_m3", _F, nullable=True, comment="入参：气相密度 kg/m³"),
        sa.Column("x_vapor_outlet", _F, nullable=True, comment="出口气相分率（入参透传）"),
        sa.Column("G_hem_kg_s", _F, nullable=True, comment="HEM 流量 kg/s"),
        sa.Column("rho_hem_kg_m3", _F, nullable=True, comment="均相密度 kg/m³"),
        sa.Column("F_t", _F, nullable=True, comment="Moody 滑脱因子"),
    ]


def _tower_curve_cols() -> list[sa.Column]:
    return [
        sa.Column("c", _F, nullable=True, comment="入参：塔特性系数"),
        sa.Column("m", _F, nullable=True, comment="入参：指数"),
        sa.Column("l_g_ratio", _F, nullable=True, comment="入参：水气比 L/G"),
        sa.Column("curve_source", _S(length=16), nullable=True, comment="曲线来源"),
        sa.Column("kav_l", _F, nullable=True, comment="冷却数 KaV/L"),
        sa.Column("formula_ref", _S(length=100), nullable=True, comment="公式溯源"),
    ]


def _tables() -> list[tuple[str, str, str, list[sa.Column]]]:
    return [
        ("surge_pressure_results", "surge_pressure_id", "PIPE_NET_SURGE_PRESSURE", _surge_cols()),
        ("three_phase_separator_results", "three_phase_separator_id", "SEP_THREE_PHASE_SEPARATOR", _three_phase_cols()),
        ("as_2360_limit_results", "as_2360_limit_id", "CV_AS_2360_LIMIT", _as2360_limit_cols()),
        ("as_2360_sizing_results", "as_2360_sizing_id", "CV_AS_2360_SIZING", _as2360_sizing_cols()),
        ("restriction_hem_results", "restriction_hem_id", "RESTRICTION_HEM", _restriction_hem_cols()),
        ("tower_curve_results", "tower_curve_id", "COOL_TOWER_TOWER_CURVE", _tower_curve_cols()),
    ]


_TABLES = (
    "surge_pressure_results",
    "three_phase_separator_results",
    "as_2360_limit_results",
    "as_2360_sizing_results",
    "restriction_hem_results",
    "tower_curve_results",
)


def upgrade() -> None:
    specs = {spec[0]: spec for spec in _tables()}
    for table_name in _TABLES:
        _create_table(*specs[table_name])


def downgrade() -> None:
    for name, _pk, _ct, _cols in reversed(_tables()):
        _drop_table(name)
