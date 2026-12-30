"""p10_043: create PSV calculation result tables (batch A).

5 tables: breathing_valve_results / api2000_normal_venting_results /
api2000_wetted_area_results / api2000_emergency_results / as1210_overpressure_results.
"""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "p10_043"
down_revision = "p10_042"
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


def _tables() -> list[tuple[str, str, str, list[sa.Column]]]:
    normal_venting_result_cols = [
        sa.Column("normal_inbreathing_m3_h", _F, nullable=True, comment="正常吸入 Nm³/h"),
        sa.Column("normal_outbreathing_m3_h", _F, nullable=True, comment="正常呼出 Nm³/h"),
        sa.Column("thermal_inbreathing_m3_h", _F, nullable=True, comment="热吸入 F34 Nm³/h"),
        sa.Column("thermal_inbreathing_table_m3_h", _F, nullable=True, comment="热吸入表值 Nm³/h"),
        sa.Column("thermal_inbreathing_best_fit_m3_h", _F, nullable=True, comment="热吸入最佳拟合 Nm³/h"),
        sa.Column("thermal_inbreathing_selected_m3_h", _F, nullable=True, comment="热吸入选定值 Nm³/h"),
        sa.Column("thermal_outbreathing_m3_h", _F, nullable=True, comment="热呼出 F36 Nm³/h"),
        sa.Column("thermal_outbreathing_table_m3_h", _F, nullable=True, comment="热呼出表值 Nm³/h"),
        sa.Column("thermal_outbreathing_selected_m3_h", _F, nullable=True, comment="热呼出选定值 Nm³/h"),
        sa.Column("total_normal_inbreathing_m3_h", _F, nullable=True, comment="总正常吸入 Nm³/h"),
        sa.Column("total_normal_outbreathing_m3_h", _F, nullable=True, comment="总正常呼出 Nm³/h"),
        sa.Column("total_normal_venting_m3_h", _F, nullable=True, comment="总正常通风 Nm³/h"),
        sa.Column("total_normal_venting_basis", sa.String(length=20), nullable=True, comment="通风控制侧"),
    ]
    normal_venting_input_cols = [
        sa.Column("tank_capacity_m3", _F, nullable=True, comment="储罐容量 m³"),
        sa.Column("max_liquid_outflow_m3_h", _F, nullable=True, comment="最大液体流出 m³/h"),
        sa.Column("max_liquid_inflow_m3_h", _F, nullable=True, comment="最大液体流入 m³/h"),
        sa.Column("flash_point_above_37p8_c", _B, nullable=True, comment="闪点/沸点分类"),
    ]
    def wetted_area_result_cols():
        return [
        sa.Column("wetted_area_m2", _F, nullable=True, comment="润湿面积 m²"),
        sa.Column("shell_wetted_area_m2", _F, nullable=True, comment="筒体润湿面积 m²"),
        sa.Column("head_wetted_area_m2", _F, nullable=True, comment="端头润湿面积 m²"),
        sa.Column("wetted_to_9140_m2", _F, nullable=True, comment="9140 mm 高度内面积 m²"),
        sa.Column("total_75pct_m2", _F, nullable=True, comment="75% 总表面积 m²"),
        sa.Column("sphere_55pct_m2", _F, nullable=True, comment="球 55% 表面积 m²"),
        sa.Column("method", sa.String(length=64), nullable=True, comment="取值方法"),
        ]
    wetted_area_input_cols = [
        sa.Column("tank_type", sa.String(length=20), nullable=True, comment="储罐型式"),
        sa.Column("diameter_mm", _F, nullable=True, comment="直径 mm"),
        sa.Column("shell_length_mm", _F, nullable=True, comment="筒体长度 mm"),
        sa.Column("elevation_mm", _F, nullable=True, comment="离地高度 mm"),
        sa.Column("head_type", sa.String(length=20), nullable=True, comment="封头型式"),
        sa.Column("base_exposed_pct", _F, nullable=True, comment="底面暴露比例 %"),
    ]
    return [
        (
            "breathing_valve_results", "breathing_valve_id", "PSV_BREATHING_VALVE",
            [
                *normal_venting_input_cols,
                sa.Column("input_thermal_inbreathing_selected_m3_h", _F, nullable=True, comment="入参：选定热吸入 Nm³/h"),
                sa.Column("input_thermal_outbreathing_selected_m3_h", _F, nullable=True, comment="入参：选定热呼出 Nm³/h"),
                sa.Column("p_design_pa", _F, nullable=True, comment="储罐设计压力 Pa"),
                *normal_venting_result_cols,
                sa.Column("venting_formula_ref", JSONB, nullable=True, comment="024 公式溯源"),
                sa.Column("pressure_setting_pa", _F, nullable=True, comment="正压起跳压力 Pa"),
                sa.Column("vacuum_setting_pa", _F, nullable=True, comment="负压起跳压力 Pa"),
                sa.Column("recommended_size_inches", sa.String(length=8), nullable=True, comment="推荐尺寸 inches"),
                sa.Column("inbreath_capacity_m3h", _F, nullable=True, comment="吸气能力 m³/h"),
                sa.Column("outbreath_capacity_m3h", _F, nullable=True, comment="排气能力 m³/h"),
                sa.Column("required_inbreath_m3h", _F, nullable=True, comment="所需吸气量 m³/h"),
                sa.Column("required_outbreath_m3h", _F, nullable=True, comment="所需排气量 m³/h"),
                sa.Column("capacity_sufficient", _B, nullable=True, comment="所选尺寸是否满足需求"),
                sa.Column("valve_formula_ref", JSONB, nullable=True, comment="选型公式溯源"),
            ],
        ),
        (
            "api2000_normal_venting_results", "api2000_normal_venting_id", "API2000_NORMAL_VENTING",
            [
                *normal_venting_input_cols,
                sa.Column("input_thermal_inbreathing_selected_m3_h", _F, nullable=True, comment="入参：选定热吸入 Nm³/h"),
                sa.Column("input_thermal_outbreathing_selected_m3_h", _F, nullable=True, comment="入参：选定热呼出 Nm³/h"),
                *normal_venting_result_cols,
                sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
            ],
        ),
        (
            "api2000_wetted_area_results", "api2000_wetted_area_id", "API2000_WETTED_AREA",
            [
                *wetted_area_input_cols,
                *wetted_area_result_cols(),
                sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
            ],
        ),
        (
            "api2000_emergency_results", "api2000_emergency_id", "API2000_EMERGENCY",
            [
                *wetted_area_input_cols,
                sa.Column("tank_volume_m3", _F, nullable=True, comment="储罐体积 m³"),
                sa.Column("relief_wetted_area_m2", _F, nullable=True, comment="手填润湿面积 m²"),
                sa.Column("design_pressure_kpa", _F, nullable=True, comment="设计压力 kPa"),
                sa.Column("vacuum_pressure_kpa", _F, nullable=True, comment="真空压力 kPa"),
                sa.Column("fire_heat_input_w", _F, nullable=True, comment="火灾热输入 W"),
                sa.Column("environment_factor", _F, nullable=True, comment="环境因子 F"),
                sa.Column("scenario", sa.String(length=20), nullable=True, comment="工况"),
                sa.Column("imperial_units", _B, nullable=True, comment="双单位输出"),
                sa.Column("latent_heat_kj_kg", _F, nullable=True, comment="汽化潜热 kJ/kg"),
                sa.Column("relieving_temp_c", _F, nullable=True, comment="泄放温度 °C"),
                sa.Column("molecular_weight_g_mol", _F, nullable=True, comment="分子量 g/mol"),
                *[c for c in wetted_area_result_cols() if c.name != "method"],
                sa.Column("wetted_area_method", sa.String(length=64), nullable=True, comment="润湿面积取值方法"),
                sa.Column("wetted_area_formula_ref", JSONB, nullable=True, comment="润湿面积公式溯源"),
                sa.Column("required_relief_rate_w", _F, nullable=True, comment="所需泄放热输入率 W"),
                sa.Column("required_relief_rate_m3_h", _F, nullable=True, comment="legacy 泄放量 m³/h"),
                sa.Column("air_equivalent_nm3_h", _F, nullable=True, comment="空气当量 Nm³/h"),
                sa.Column("scenario_used", sa.String(length=20), nullable=True, comment="实际工况"),
                sa.Column("formula_used", sa.String(length=200), nullable=True, comment="公式描述"),
                sa.Column("imperial_conversion", JSONB, nullable=True, comment="imperial 双单位输出"),
                sa.Column("relief_formula_ref", JSONB, nullable=True, comment="泄放公式溯源"),
            ],
        ),
        (
            "as1210_overpressure_results", "as1210_overpressure_id", "AS1210_OVERPRESSURE",
            [
                sa.Column("relief_mawp_kpa", _F, nullable=True, comment="MAWP kPa"),
                sa.Column("relief_tube_rupture_mass_kg_s", _F, nullable=True, comment="管破裂质量流量 kg/s"),
                sa.Column("relief_control_valve_failure_mode", sa.String(length=20), nullable=True, comment="控制阀失效模式"),
                sa.Column("relief_fire_case_wetted_area_m2", _F, nullable=True, comment="火灾润湿面积 m²"),
                sa.Column("relief_as1210_pressure_factor", _F, nullable=True, comment="AS 1210 压力因子"),
                sa.Column("relief_scenario", sa.String(length=30), nullable=True, comment="AS 1210 工况"),
                sa.Column("relief_environment_factor", _F, nullable=True, comment="环境因子 F"),
                sa.Column("relief_delta_h_vap_kj_kg", _F, nullable=True, comment="汽化潜热 kJ/kg"),
                sa.Column("relief_use_xls_convention", _B, nullable=True, comment="XLS 口径 208/2260"),
                sa.Column("relief_fire_case_coefficient", _F, nullable=True, comment="火灾热输入系数"),
                sa.Column("relief_fire_case_exponent", _F, nullable=True, comment="火灾热输入指数"),
                sa.Column("relief_fire_case_standard", sa.String(length=20), nullable=True, comment="火灾标准"),
                sa.Column("relief_imperial_units", _B, nullable=True, comment="双单位输出"),
                sa.Column("fire_wetted_area_m2", _F, nullable=True, comment="火灾润湿面积 m²"),
                sa.Column("fire_latent_heat_kj_kg", _F, nullable=True, comment="汽化潜热 kJ/kg"),
                sa.Column("fire_environment_factor_F", _F, nullable=True, comment="环境因子 F"),
                sa.Column("fire_case_standard", sa.String(length=20), nullable=True, comment="火灾标准"),
                sa.Column("fire_m_gas_stored_kg", _F, nullable=True, comment="气体储罐质量 kg"),
                sa.Column("fire_c_w_kj_per_m3_k", _F, nullable=True, comment="壁面体积热容 kJ/(m³·K)"),
                sa.Column("fire_t_wall_m", _F, nullable=True, comment="壁厚 m"),
                sa.Column("fire_t_o_k", _F, nullable=True, comment="设计温度 K"),
                sa.Column("fire_t_r_k", _F, nullable=True, comment="泄放温度 K"),
                sa.Column("fire_m_p_prime_kg_s", _F, nullable=True, comment="其他泄放流量 kg/s"),
                sa.Column("relief_required_set_pressure_kpa", _F, nullable=True, comment="设定压力 kPa"),
                sa.Column("relief_required_relief_capacity_kg_s", _F, nullable=True, comment="所需泄放容量 kg/s"),
                sa.Column("relief_as_standard", sa.String(length=64), nullable=True, comment="适用标准条款"),
                sa.Column("relief_pressure_factor", _F, nullable=True, comment="实际压力因子"),
                sa.Column("relief_imperial_conversion", JSONB, nullable=True, comment="imperial 双单位输出"),
                sa.Column("relief_formula_ref", JSONB, nullable=True, comment="sizing 公式溯源"),
                sa.Column("fire_case_required_mass_flow_kg_s", _F, nullable=True, comment="火况所需质量流量 kg/s"),
                sa.Column("fire_case_formula_ref", JSONB, nullable=True, comment="火况公式溯源"),
                sa.Column("capacity_basis", sa.String(length=20), nullable=True, comment="用户选择：relief_sizing/fire_case/max"),
                sa.Column("selected_capacity_kg_s", _F, nullable=True, comment="所选泄放容量 kg/s"),
            ],
        ),
    ]


_TABLES = (
    "breathing_valve_results",
    "api2000_normal_venting_results",
    "api2000_wetted_area_results",
    "api2000_emergency_results",
    "as1210_overpressure_results",
)


def upgrade() -> None:
    """Create the 5 PSV calculation result tables."""
    specs = {spec[0]: spec for spec in _tables()}
    for table_name in _TABLES:
        _create_table(*specs[table_name])


def downgrade() -> None:
    """Drop the 5 PSV calculation result tables."""
    for name, _pk, _ct, _cols in reversed(_tables()):
        _drop_table(name)
