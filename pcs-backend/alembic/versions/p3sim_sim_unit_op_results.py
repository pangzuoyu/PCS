"""P3.x SIM-15: sim_unit_op_results + 6 专用结果表.

spec §5.5 + audit V2.0 E-1：
- sim_unit_op_results 主表：13 类单元公共字段
  （unit_uid/unit_type/iterations/convergence/raw_summary_json）
- 6 类专用表（1:1 FK → sim_unit_op_results.unit_op_id）：
  - sim_reactor_results / sim_cstr_results / sim_compressor_results /
    sim_splitter_results / sim_stca_results / sim_calculator_results
- FK：sim_unit_op_results.import_id → sim_imports.import_id（ON DELETE CASCADE）
- 索引：import_id + unit_type + (import_id, unit_uid) UNIQUE

Revision ID: p3sim_sim_unit_op_results
Revises: p3sim_sim_tower_results
"""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "p3sim_sim_unit_op_results"
down_revision = "p3sim_sim_tower_results"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """SIM 单元操作结果主表 sim_unit_op_results 创建（P3.2 SIM 批次).

    步骤：
    - 主表 sim_unit_op_results：unit_op_id (PK UUID) + import_id (FK→sim_imports) +
      unit_uid + unit_type + convergence_status + iterations +
      raw_summary_json (JSONB, 原始 PRO/II 输出) +
      feed_streams_json (JSONB, 进料物流) +
      product_streams_json (JSONB, 出料物流) +
      is_unreliable (Boolean, PRO/II 标记) + created_at (TZ default now())
    - 索引：import_id（按 import 反查）+ unit_uid（自然码定位）
    - 派生表：sim_unit_op_warnings（warnings BLOCK/WARN/INFO 分桶）

    业务：SIM 导入 → 单元操作级结果落库（柱/塔/换热器/反应器等）。
    与 sim_imports 关系：sim_imports 为批次头；sim_unit_op_results 为行项。
    """
    # 主表
    op.create_table(
        "sim_unit_op_results",
        sa.Column("unit_op_id", sa.Uuid(), primary_key=True),
        sa.Column("import_id", sa.Uuid(), nullable=False),
        sa.Column("unit_uid", sa.String(length=100), nullable=False),
        sa.Column("unit_type", sa.String(length=30), nullable=False),
        sa.Column("convergence_status", sa.String(length=30), nullable=True),
        sa.Column("iterations", sa.Integer(), nullable=True),
        sa.Column(
            "raw_summary_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "feed_streams_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "product_streams_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "is_unreliable", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["import_id"], ["sim_imports.import_id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint("import_id", "unit_uid", name="uq_sim_unit_op_results_import_uid"),
    )
    op.create_index("ix_sim_unit_op_results_import_id", "sim_unit_op_results", ["import_id"], if_not_exists=True)
    op.create_index("ix_sim_unit_op_results_unit_type", "sim_unit_op_results", ["unit_type"], if_not_exists=True)

    # 6 专用表（PK 同时作 FK 到 sim_unit_op_results）
    op.create_table(
        "sim_reactor_results",
        sa.Column("unit_op_id", sa.Uuid(), primary_key=True),
        sa.Column("operation_mode", sa.String(length=30), nullable=True),
        sa.Column("rxset_id", sa.String(length=100), nullable=True),
        sa.Column("reactions_count", sa.Integer(), nullable=True),
        sa.Column(
            "conversions_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["unit_op_id"], ["sim_unit_op_results.unit_op_id"], ondelete="CASCADE"
        ),
    )
    op.create_table(
        "sim_cstr_results",
        sa.Column("unit_op_id", sa.Uuid(), primary_key=True),
        sa.Column("residence_time_min", sa.Float(), nullable=True),
        sa.Column("volume_m3", sa.Float(), nullable=True),
        sa.Column("outlet_temperature_k", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(
            ["unit_op_id"], ["sim_unit_op_results.unit_op_id"], ondelete="CASCADE"
        ),
    )
    op.create_table(
        "sim_compressor_results",
        sa.Column("unit_op_id", sa.Uuid(), primary_key=True),
        sa.Column("outlet_pressure_kpa", sa.Float(), nullable=True),
        sa.Column("polytropic_exponent", sa.Float(), nullable=True),
        sa.Column("work_kw", sa.Float(), nullable=True),
        sa.Column("efficiency", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(
            ["unit_op_id"], ["sim_unit_op_results.unit_op_id"], ondelete="CASCADE"
        ),
    )
    op.create_table(
        "sim_splitter_results",
        sa.Column("unit_op_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "outlets_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["unit_op_id"], ["sim_unit_op_results.unit_op_id"], ondelete="CASCADE"
        ),
    )
    op.create_table(
        "sim_stca_results",
        sa.Column("unit_op_id", sa.Uuid(), primary_key=True),
        sa.Column("ovhd_stream", sa.String(length=100), nullable=True),
        sa.Column("btms_stream", sa.String(length=100), nullable=True),
        sa.Column("actual_reflux_ratio", sa.Float(), nullable=True),
        sa.Column("min_reflux_ratio", sa.Float(), nullable=True),
        sa.Column("num_theoretical_stages", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["unit_op_id"], ["sim_unit_op_results.unit_op_id"], ondelete="CASCADE"
        ),
    )
    op.create_table(
        "sim_calculator_results",
        sa.Column("unit_op_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "sequence_streams_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["unit_op_id"], ["sim_unit_op_results.unit_op_id"], ondelete="CASCADE"
        ),
    )


def downgrade() -> None:
    """sim_unit_op_results + 6 单元类型子表 + 2 索引删除（P3.2 SIM 落地逆向).

    步骤：
    - DROP TABLE sim_calculator_results（子表）
    - DROP TABLE sim_stca_results
    - DROP TABLE sim_splitter_results
    - DROP TABLE sim_compressor_results
    - DROP TABLE sim_cstr_results
    - DROP TABLE sim_reactor_results
    - DROP INDEX ix_sim_unit_op_results_unit_type
    - DROP INDEX ix_sim_unit_op_results_import_id
    - DROP TABLE sim_unit_op_results（主表）

    业务：与 upgrade 互逆；SIM 单元操作结果主表 + 6 单元类型子表（calculator/
    stca/splitter/compressor/cstr/reactor）+ 2 索引全清。先删子表（FK CASCADE
    兜底）后删主表。
    """
    op.drop_table("sim_calculator_results", if_exists=True)
    op.drop_table("sim_stca_results", if_exists=True)
    op.drop_table("sim_splitter_results", if_exists=True)
    op.drop_table("sim_compressor_results", if_exists=True)
    op.drop_table("sim_cstr_results", if_exists=True)
    op.drop_table("sim_reactor_results", if_exists=True)
    op.drop_index("ix_sim_unit_op_results_unit_type", table_name="sim_unit_op_results", if_exists=True)
    op.drop_index("ix_sim_unit_op_results_import_id", table_name="sim_unit_op_results", if_exists=True)
    op.drop_table("sim_unit_op_results", if_exists=True)
