"""p10_044: create PIPE calculation result tables (batch B).

12 tables:
line_sizing_results / linked_line_sizing_results / eaton_holdup_results /
cunliffe_slug_catcher_results / api14e_erosion_results /
api14e_pressure_drop_results / salama_venkatesh_erosion_results /
api14e_pipe_size_results / api14e_pipe_chain_results /
beggs_brill_holdup_results / wall_thickness_seamless_results /
wall_thickness_welded_results.
"""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "p10_044"
down_revision = "p10_043"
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


def _line_cols() -> list[sa.Column]:
    return [
        # 入参
        sa.Column("fluid_phase", _S(length=10), nullable=True, comment="流体相态"),
        sa.Column("input_inlet_pressure_kpa", _F, nullable=True, comment="入参：入口压力 kPaa"),
        sa.Column("viscosity_cp", _F, nullable=True, comment="入参：粘度 cP"),
        sa.Column("inlet_temperature_c", _F, nullable=True, comment="入参：入口温度 °C"),
        sa.Column("input_inner_diameter_mm", _F, nullable=True, comment="入参：内径 mm"),
        sa.Column("nominal_size_mm", _F, nullable=True, comment="入参：DN mm"),
        sa.Column("nominal_size_in", _S(length=20), nullable=True, comment="入参：NPS in"),
        sa.Column("schedule", _S(length=20), nullable=True, comment="入参：壁厚系列"),
        sa.Column("roughness_m", _F, nullable=True, comment="入参：粗糙度 m"),
        sa.Column("pipe_material", _S(length=30), nullable=True, comment="入参：管材"),
        sa.Column("input_mass_flow_kg_h", _F, nullable=True, comment="入参：质量流量 kg/h"),
        sa.Column("input_volumetric_flow_m3_h", _F, nullable=True, comment="入参：体积流量 m³/h"),
        sa.Column("input_density_kg_m3", _F, nullable=True, comment="入参：密度 kg/m³"),
        sa.Column("molecular_weight", _F, nullable=True, comment="入参：分子量"),
        sa.Column("compressibility", _F, nullable=True, comment="入参：压缩因子"),
        sa.Column("gas_k", _F, nullable=True, comment="入参：绝热指数"),
        sa.Column("design_margin_pct", _F, nullable=True, comment="入参：设计裕量 %"),
        sa.Column("elevation_change_m", _F, nullable=True, comment="入参：标高变化 m"),
        sa.Column("fittings", JSONB, nullable=True, comment="入参：管件列表"),
        sa.Column("fittings_method", _S(length=20), nullable=True, comment="入参：管件方法"),
        sa.Column("pressure_drop_items_kpa", JSONB, nullable=True, comment="入参：自定义压降"),
        sa.Column("erosional_c_factor", _F, nullable=True, comment="入参：冲蚀常数 C"),
        sa.Column("linked_to_previous", _B, nullable=True, comment="入参：是否接上一条"),
        # 结果
        sa.Column("inner_diameter_mm", _F, nullable=True, comment="内径 mm"),
        sa.Column("outer_diameter_mm", _F, nullable=True, comment="外径 mm"),
        sa.Column("wall_thickness_mm", _F, nullable=True, comment="壁厚 mm"),
        sa.Column("density_kg_m3", _F, nullable=True, comment="密度 kg/m³"),
        sa.Column("outlet_density_kg_m3", _F, nullable=True, comment="出口密度 kg/m³"),
        sa.Column("mass_flow_kg_h", _F, nullable=True, comment="质量流量 kg/h"),
        sa.Column("volumetric_flow_m3_h", _F, nullable=True, comment="体积流量 m³/h"),
        sa.Column("outlet_volumetric_flow_m3_h", _F, nullable=True, comment="出口体积流量 m³/h"),
        sa.Column("reynolds", _F, nullable=True, comment="雷诺数"),
        sa.Column("friction_factor", _F, nullable=True, comment="摩擦系数"),
        sa.Column("flow_regime", _S(length=30), nullable=True, comment="流态"),
        sa.Column("confidence", _S(length=30), nullable=True, comment="置信度"),
        sa.Column("inlet_velocity_m_s", _F, nullable=True, comment="入口流速 m/s"),
        sa.Column("outlet_velocity_m_s", _F, nullable=True, comment="出口流速 m/s"),
        sa.Column("pressure_drop_kpa_per_100m", _F, nullable=True, comment="压降梯度 kPa/100m"),
        sa.Column("design_pressure_drop_kpa_per_100m", _F, nullable=True, comment="设计压降梯度 kPa/100m"),
        sa.Column("straight_length_m", _F, nullable=True, comment="直管长度 m"),
        sa.Column("fittings_equivalent_length_m", _F, nullable=True, comment="管件当量长度 m"),
        sa.Column("total_equivalent_length_m", _F, nullable=True, comment="总当量长度 m"),
        sa.Column("friction_drop_kpa", _F, nullable=True, comment="摩擦压降 kPa"),
        sa.Column("design_friction_drop_kpa", _F, nullable=True, comment="设计摩擦压降 kPa"),
        sa.Column("static_head_dp_kpa", _F, nullable=True, comment="静压头 kPa"),
        sa.Column("custom_pressure_drop_kpa", _F, nullable=True, comment="自定义压降 kPa"),
        sa.Column("design_total_drop_kpa", _F, nullable=True, comment="设计总压降 kPa"),
        sa.Column("inlet_pressure_kpa", _F, nullable=True, comment="入口压力 kPa"),
        sa.Column("outlet_pressure_kpa", _F, nullable=True, comment="出口压力 kPa"),
        sa.Column("cumulative_design_total_drop_kpa", _F, nullable=True, comment="累计设计总压降 kPa"),
        sa.Column("pressure_drop_pct_of_inlet", _F, nullable=True, comment="压降占入口压力 %"),
        sa.Column("noise_velocity_limit_m_s", _F, nullable=True, comment="噪声限 m/s"),
        sa.Column("sonic_velocity_m_s", _F, nullable=True, comment="声速 m/s"),
        sa.Column("erosional_velocity_limit_m_s", _F, nullable=True, comment="冲蚀限 m/s"),
        sa.Column("warnings", JSONB, nullable=True, comment="警告列表"),
    ]


def _tables() -> list[tuple[str, str, str, list[sa.Column]]]:
    return [
        (
            "line_sizing_results", "line_sizing_id", "PIPE_LINE_SIZING",
            _line_cols(),
        ),
        (
            "linked_line_sizing_results", "linked_line_sizing_id", "PIPE_LINKED_LINES",
            [
                sa.Column("chain_tag", _S(length=50), nullable=False, comment="链分组位号"),
                sa.Column("chain_index", _I(), nullable=False, comment="链内序号（0 起）"),
                *_line_cols(),
            ],
        ),
        (
            "eaton_holdup_results", "eaton_holdup_id", "PIPE_EATON_HOLDUP",
            [
                sa.Column("pipe_diameter_m", _F, nullable=True, comment="入参：管内径 m"),
                sa.Column("pressure_kpa_abs", _F, nullable=True, comment="入参：运行压力 kPa(a)"),
                sa.Column("base_pressure_kpa_abs", _F, nullable=True, comment="入参：基准压力 kPa(a)"),
                sa.Column("gas_flow_m3_s", _F, nullable=True, comment="入参：气相流量 m³/s"),
                sa.Column("liquid_flow_m3_s", _F, nullable=True, comment="入参：液相流量 m³/s"),
                sa.Column("liquid_viscosity_pa_s", _F, nullable=True, comment="入参：液相粘度 Pa·s"),
                sa.Column("liquid_density_kg_m3", _F, nullable=True, comment="入参：液相密度 kg/m³"),
                sa.Column("surface_tension_n_m", _F, nullable=True, comment="入参：表面张力 N/m"),
                sa.Column("pipe_length_m", _F, nullable=True, comment="入参：管长 m"),
                sa.Column("v_sg_m_s", _F, nullable=True, comment="气相表观速度 m/s"),
                sa.Column("v_sl_m_s", _F, nullable=True, comment="液相表观速度 m/s"),
                sa.Column("v_sg_ft_s", _F, nullable=True, comment="气相表观速度 ft/s"),
                sa.Column("v_sl_ft_s", _F, nullable=True, comment="液相表观速度 ft/s"),
                sa.Column("n_lv", _F, nullable=True, comment="液相速度数 N_LV"),
                sa.Column("n_gv", _F, nullable=True, comment="气相速度数 N_GV"),
                sa.Column("n_d", _F, nullable=True, comment="管径数 N_D"),
                sa.Column("n_l", _F, nullable=True, comment="液相粘度数 N_L"),
                sa.Column("n_e", _F, nullable=True, comment="Eaton 数 N_E"),
                sa.Column("liquid_holdup_fraction", _F, nullable=True, comment="持液率"),
                sa.Column("holdup_volume_m3", _F, nullable=True, comment="持液体积 m³"),
                sa.Column("ne_in_valid_range", _B, nullable=True, comment="N_E 是否在有效范围"),
                sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
            ],
        ),
        (
            "cunliffe_slug_catcher_results", "cunliffe_slug_catcher_id",
            "PIPE_CUNLIFFE_SLUG_CATCHER",
            [
                sa.Column("initial_gas_flow_mm3_d", _F, nullable=True, comment="入参：初始气量 MMsm³/d"),
                sa.Column("final_gas_flow_mm3_d", _F, nullable=True, comment="入参：最终气量 MMsm³/d"),
                sa.Column("initial_liquid_holdup_m3", _F, nullable=True, comment="入参：初始持液量 m³"),
                sa.Column("final_liquid_holdup_m3", _F, nullable=True, comment="入参：最终持液量 m³"),
                sa.Column("initial_condensate_rate_m3_h", _F, nullable=True, comment="入参：初始凝液量 m³/h"),
                sa.Column("final_condensate_rate_m3_h", _F, nullable=True, comment="入参：最终凝液量 m³/h"),
                sa.Column("initial_water_rate_m3_h", _F, nullable=True, comment="入参：初始水量 m³/h"),
                sa.Column("final_water_rate_m3_h", _F, nullable=True, comment="入参：最终水量 m³/h"),
                sa.Column("max_liquid_outflow_rate_m3_h", _F, nullable=True, comment="入参：最大排液量 m³/h"),
                sa.Column("initial_gas_flow_mmscf_d", _F, nullable=True, comment="初始气量 MMscf/d"),
                sa.Column("final_gas_flow_mmscf_d", _F, nullable=True, comment="最终气量 MMscf/d"),
                sa.Column("initial_liquid_holdup_bbl", _F, nullable=True, comment="初始持液量 bbl"),
                sa.Column("final_liquid_holdup_bbl", _F, nullable=True, comment="最终持液量 bbl"),
                sa.Column("initial_condensate_rate_bbl_h", _F, nullable=True, comment="初始凝液量 bbl/h"),
                sa.Column("final_condensate_rate_bbl_h", _F, nullable=True, comment="最终凝液量 bbl/h"),
                sa.Column("initial_gor_bbl_mmscf", _F, nullable=True, comment="初始气油比 bbl/MMscf"),
                sa.Column("final_gor_bbl_mmscf", _F, nullable=True, comment="最终气油比 bbl/MMscf"),
                sa.Column("initial_water_rate_bbl_h", _F, nullable=True, comment="初始水量 bbl/h"),
                sa.Column("final_water_rate_bbl_h", _F, nullable=True, comment="最终水量 bbl/h"),
                sa.Column("initial_total_liquid_rate_m3_h", _F, nullable=True, comment="初始总液量 m³/h"),
                sa.Column("final_total_liquid_rate_m3_h", _F, nullable=True, comment="最终总液量 m³/h"),
                sa.Column("initial_total_liquid_rate_bbl_h", _F, nullable=True, comment="初始总液量 bbl/h"),
                sa.Column("final_total_liquid_rate_bbl_h", _F, nullable=True, comment="最终总液量 bbl/h"),
                sa.Column("initial_liquid_residence_time_h", _F, nullable=True, comment="初始停留时间 h"),
                sa.Column("final_liquid_residence_time_h", _F, nullable=True, comment="最终停留时间 h"),
                sa.Column("incremental_liquid_flowrate_m3_h", _F, nullable=True, comment="增量液量 m³/h"),
                sa.Column("incremental_liquid_flowrate_bbl_h", _F, nullable=True, comment="增量液量 bbl/h"),
                sa.Column("transition_period_flowrate_m3_h", _F, nullable=True, comment="过渡期流量 m³/h"),
                sa.Column("transition_period_flowrate_bbl_h", _F, nullable=True, comment="过渡期流量 bbl/h"),
                sa.Column("max_liquid_outflow_rate_bbl_h", _F, nullable=True, comment="最大排液量 bbl/h"),
                sa.Column("liquid_accumulation_m3", _F, nullable=True, comment="积液量 m³"),
                sa.Column("liquid_accumulation_bbl", _F, nullable=True, comment="积液量 bbl"),
                sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
            ],
        ),
        (
            "api14e_erosion_results", "api14e_erosion_id", "PIPE_API14E_EROSION",
            [
                sa.Column("rho_mix_kg_m3", _F, nullable=True, comment="入参：混合密度 kg/m³"),
                sa.Column("service_type", _S(length=30), nullable=True, comment="入参：工况类型"),
                sa.Column("c_factor", _F, nullable=True, comment="入参：C 因子"),
                sa.Column("mass_flow_kg_s", _F, nullable=True, comment="入参：质量流量 kg/s"),
                sa.Column("pipe_diameter_m", _F, nullable=True, comment="入参：管内径 m"),
                sa.Column("imperial_units", _B, nullable=True, comment="入参：英制输出"),
                sa.Column("v_e_m_s", _F, nullable=True, comment="冲蚀速度 m/s"),
                sa.Column("actual_v_m_s", _F, nullable=True, comment="实际流速 m/s"),
                sa.Column("is_erosion_safe", _B, nullable=True, comment="是否安全"),
                sa.Column("imperial_conversion", JSONB, nullable=True, comment="英制换算"),
                sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
            ],
        ),
        (
            "api14e_pressure_drop_results", "api14e_pressure_drop_id",
            "PIPE_API14E_PRESSURE_DROP",
            [
                sa.Column("mass_flow_kg_s", _F, nullable=True, comment="入参：质量流量 kg/s"),
                sa.Column("rho_mix_kg_m3", _F, nullable=True, comment="入参：混合密度 kg/m³"),
                sa.Column("pipe_diameter_m", _F, nullable=True, comment="入参：管内径 m"),
                sa.Column("equivalent_length_m", _F, nullable=True, comment="入参：当量长度 m"),
                sa.Column("imperial_units", _B, nullable=True, comment="入参：英制输出"),
                sa.Column("pressure_drop_per_length_kpa_m", _F, nullable=True, comment="压降梯度 kPa/m"),
                sa.Column("pressure_drop_total_kpa", _F, nullable=True, comment="总压降 kPa"),
                sa.Column("imperial_conversion", JSONB, nullable=True, comment="英制换算"),
                sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
            ],
        ),
        (
            "salama_venkatesh_erosion_results", "salama_venkatesh_erosion_id",
            "PIPE_SALAMA_VENKATESH",
            [
                sa.Column("mass_flow_kg_s", _F, nullable=True, comment="入参：质量流量 kg/s"),
                sa.Column("rho_mix_kg_m3", _F, nullable=True, comment="入参：混合密度 kg/m³"),
                sa.Column("pipe_diameter_m", _F, nullable=True, comment="入参：管内径 m"),
                sa.Column("equivalent_length_m", _F, nullable=True, comment="入参：当量长度 m"),
                sa.Column("erosion_rate_mpy", _F, nullable=True, comment="入参：允许冲蚀速率 mpy"),
                sa.Column("material_hardness_kpa", _F, nullable=True, comment="入参：材料硬度 kPa"),
                sa.Column("sand_flow_rate", _F, nullable=True, comment="入参：砂流量"),
                sa.Column("erosive_wear_coefficient", _F, nullable=True, comment="入参：冲蚀磨损系数"),
                sa.Column("impingement_angle_coefficient", _F, nullable=True, comment="入参：冲击角系数"),
                sa.Column("dimensional_correction_factor", _F, nullable=True, comment="入参：尺寸修正系数"),
                sa.Column("imperial_units", _B, nullable=True, comment="入参：英制输出"),
                sa.Column("v_e_m_s", _F, nullable=True, comment="冲蚀速度 m/s"),
                sa.Column("actual_v_m_s", _F, nullable=True, comment="实际流速 m/s"),
                sa.Column("is_erosion_safe", _B, nullable=True, comment="是否安全"),
                sa.Column("pressure_drop_per_length_kpa_m", _F, nullable=True, comment="压降梯度 kPa/m"),
                sa.Column("pressure_drop_total_kpa", _F, nullable=True, comment="总压降 kPa"),
                sa.Column("imperial_conversion", JSONB, nullable=True, comment="英制换算"),
                sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
            ],
        ),
        (
            "api14e_pipe_size_results", "api14e_pipe_size_id",
            "PIPE_API14E_PIPE_SIZE",
            [
                sa.Column("mass_flow_kg_s", _F, nullable=True, comment="入参：质量流量 kg/s"),
                sa.Column("rho_L_kg_m3", _F, nullable=True, comment="入参：液相密度 kg/m³"),
                sa.Column("rho_V_kg_m3", _F, nullable=True, comment="入参：气相密度 kg/m³"),
                sa.Column("void_fraction", _F, nullable=True, comment="入参：空隙率"),
                sa.Column("c_factor", _F, nullable=True, comment="入参：C 因子"),
                sa.Column("surface_tension_n_m", _F, nullable=True, comment="入参：表面张力 N/m"),
                sa.Column("imperial_units", _B, nullable=True, comment="入参：英制输出"),
                sa.Column("d_min_m", _F, nullable=True, comment="最小管径 m"),
                sa.Column("v_e_m_s", _F, nullable=True, comment="冲蚀速度 m/s"),
                sa.Column("v_turner_m_s", _F, nullable=True, comment="Turner 临界速度 m/s"),
                sa.Column("is_liquid_unloading_safe", _B, nullable=True, comment="是否满足携液"),
                sa.Column("imperial_conversion", JSONB, nullable=True, comment="英制换算"),
                sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
            ],
        ),
        (
            "api14e_pipe_chain_results", "api14e_pipe_chain_id",
            "PIPE_API14E_PIPE_CHAIN",
            [
                sa.Column("oil_flow_m3_d", _F, nullable=True, comment="入参：产油量 m³/d"),
                sa.Column("gas_oil_ratio_m3_m3", _F, nullable=True, comment="入参：气油比 m³/m³"),
                sa.Column("oil_specific_gravity", _F, nullable=True, comment="入参：原油相对密度"),
                sa.Column("gas_specific_gravity", _F, nullable=True, comment="入参：气体相对密度"),
                sa.Column("inlet_pressure_barg", _F, nullable=True, comment="入参：入口压力 barg"),
                sa.Column("inlet_temperature_c", _F, nullable=True, comment="入参：入口温度 °C"),
                sa.Column("gas_compressibility", _F, nullable=True, comment="入参：气体压缩因子"),
                sa.Column("c_factor", _F, nullable=True, comment="入参：C 因子"),
                sa.Column("nominal_size_in", _S(length=20), nullable=True, comment="入参：公称尺寸 in"),
                sa.Column("schedule", _S(length=20), nullable=True, comment="入参：壁厚系列"),
                sa.Column("equivalent_length_m", _F, nullable=True, comment="入参：当量长度 m"),
                sa.Column("assumed_mawp_barg", _F, nullable=True, comment="入参：假定 MAWP barg"),
                sa.Column("imperial_units", _B, nullable=True, comment="入参：英制输出"),
                sa.Column("rho_mix_kg_m3", _F, nullable=True, comment="混合密度 kg/m³"),
                sa.Column("v_e_m_s", _F, nullable=True, comment="冲蚀速度 m/s"),
                sa.Column("d_min_mm", _F, nullable=True, comment="最小管径 mm"),
                sa.Column("selected_pipe_table_index", _I(), nullable=True, comment="选中管表索引"),
                sa.Column("selected_nominal_size_in", _S(length=20), nullable=True, comment="选中公称尺寸 in"),
                sa.Column("selected_od_mm", _F, nullable=True, comment="选中外径 mm"),
                sa.Column("selected_wall_thickness_mm", _F, nullable=True, comment="选中壁厚 mm"),
                sa.Column("selected_id_mm", _F, nullable=True, comment="选中内径 mm"),
                sa.Column("selected_schedule", _S(length=20), nullable=True, comment="选中壁厚系列"),
                sa.Column("total_mass_flow_kg_h", _F, nullable=True, comment="总质量流量 kg/h"),
                sa.Column("v_inlet_m_s", _F, nullable=True, comment="入口流速 m/s"),
                sa.Column("v_outlet_m_s", _F, nullable=True, comment="出口流速 m/s"),
                sa.Column("is_erosion_safe", _B, nullable=True, comment="是否满足冲蚀"),
                sa.Column("pressure_drop_per_length_bar_per_m", _F, nullable=True, comment="压降梯度 bar/m"),
                sa.Column("pressure_drop_total_bar", _F, nullable=True, comment="总压降 bar"),
                sa.Column("mawp_barg", _F, nullable=True, comment="MAWP barg"),
                sa.Column("imperial_conversion", JSONB, nullable=True, comment="英制换算"),
                sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
            ],
        ),
        (
            "beggs_brill_holdup_results", "beggs_brill_holdup_id",
            "PIPE_BEGGS_BRILL",
            [
                sa.Column("v_sl_m_s", _F, nullable=True, comment="入参：液相表观速度 m/s"),
                sa.Column("v_sg_m_s", _F, nullable=True, comment="入参：气相表观速度 m/s"),
                sa.Column("pipe_diameter_m", _F, nullable=True, comment="入参：管内径 m"),
                sa.Column("pipe_inclination_deg", _F, nullable=True, comment="入参：倾角 °"),
                sa.Column("rho_L_kg_m3", _F, nullable=True, comment="入参：液相密度 kg/m³"),
                sa.Column("rho_V_kg_m3", _F, nullable=True, comment="入参：气相密度 kg/m³"),
                sa.Column("mu_L_pa_s", _F, nullable=True, comment="入参：液相粘度 Pa·s"),
                sa.Column("mu_V_pa_s", _F, nullable=True, comment="入参：气相粘度 Pa·s"),
                sa.Column("sigma_n_m", _F, nullable=True, comment="入参：表面张力 N/m"),
                sa.Column("imperial_units", _B, nullable=True, comment="入参：英制输出"),
                sa.Column("flow_pattern", _S(length=20), nullable=True, comment="流型"),
                sa.Column("h_l_theta0", _F, nullable=True, comment="水平管持液率"),
                sa.Column("h_l_theta", _F, nullable=True, comment="倾角修正持液率"),
                sa.Column("froude_number", _F, nullable=True, comment="Froude 数"),
                sa.Column("is_beggs_brill_valid", _B, nullable=True, comment="适用范围校验"),
                sa.Column("imperial_conversion", JSONB, nullable=True, comment="英制换算"),
                sa.Column("formula_ref", JSONB, nullable=True, comment="公式溯源"),
            ],
        ),
        (
            "wall_thickness_seamless_results", "wall_thickness_seamless_id",
            "PIPE_WALL_THICKNESS_SEAMLESS",
            [
                sa.Column("P_MPa", _F, nullable=True, comment="入参：设计压力 MPa"),
                sa.Column("D_mm", _F, nullable=True, comment="入参：管外径 mm"),
                sa.Column("S_MPa", _F, nullable=True, comment="入参：许用应力 MPa"),
                sa.Column("E", _F, nullable=True, comment="入参：质量系数"),
                sa.Column("Y", _F, nullable=True, comment="入参：温度系数"),
                sa.Column("c_mm", _F, nullable=True, comment="入参：腐蚀裕度 mm"),
                sa.Column("t_calc_mm", _F, nullable=True, comment="计算壁厚 mm"),
                sa.Column("t_nominal_mm", _F, nullable=True, comment="公称壁厚 mm"),
                sa.Column("schedule", _S(length=20), nullable=True, comment="圆整标准 Sch"),
            ],
        ),
        (
            "wall_thickness_welded_results", "wall_thickness_welded_id",
            "PIPE_WALL_THICKNESS_WELDED",
            [
                sa.Column("P_MPa", _F, nullable=True, comment="入参：设计压力 MPa"),
                sa.Column("D_mm", _F, nullable=True, comment="入参：管外径 mm"),
                sa.Column("S_MPa", _F, nullable=True, comment="入参：许用应力 MPa"),
                sa.Column("E", _F, nullable=True, comment="入参：质量系数"),
                sa.Column("Y", _F, nullable=True, comment="入参：温度系数"),
                sa.Column("W", _F, nullable=True, comment="入参：焊缝减弱系数"),
                sa.Column("c_mm", _F, nullable=True, comment="入参：腐蚀裕度 mm"),
                sa.Column("t_calc_mm", _F, nullable=True, comment="计算壁厚 mm"),
                sa.Column("t_nominal_mm", _F, nullable=True, comment="公称壁厚 mm"),
                sa.Column("schedule", _S(length=20), nullable=True, comment="圆整标准 Sch"),
            ],
        ),
    ]


_TABLES = (
    "line_sizing_results",
    "linked_line_sizing_results",
    "eaton_holdup_results",
    "cunliffe_slug_catcher_results",
    "api14e_erosion_results",
    "api14e_pressure_drop_results",
    "salama_venkatesh_erosion_results",
    "api14e_pipe_size_results",
    "api14e_pipe_chain_results",
    "beggs_brill_holdup_results",
    "wall_thickness_seamless_results",
    "wall_thickness_welded_results",
)


def upgrade() -> None:
    """Create the 12 PIPE calculation result tables."""
    specs = {spec[0]: spec for spec in _tables()}
    for table_name in _TABLES:
        _create_table(*specs[table_name])


def downgrade() -> None:
    """Drop the 12 PIPE calculation result tables."""
    for name, _pk, _ct, _cols in reversed(_tables()):
        _drop_table(name)
