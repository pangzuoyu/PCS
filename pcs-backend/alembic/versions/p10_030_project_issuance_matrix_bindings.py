"""P10 · 批 2：新增 `project_issuance_matrix_bindings`（**签发链**矩阵绑定）。

## 为什么另起一张表（人裁 2026-12-18 · 批 2 Task 2b）

**矩阵粒度 = 交付物类型 × 目的** ⇒ 同一个计算书，先发 `ISSUED_FOR_DESIGN`
用 IFD 的矩阵，再发 `ISSUED_FOR_CONSTRUCTION` 用 IFC 的矩阵
⇒ ⇒ ⇒ **同一项目同一交付物类型会有多张矩阵**
⇒ ⇒ ⇒ 旧表 `project_signature_matrix_bindings` 的
`UNIQUE(project_id, module)` **放不下**。

⇒ 所以**批准链**与**签发链**分成两张绑定表：

| 链 | 表 | 键 |
|---|---|---|
| 批准链（记录送审）| `project_signature_matrix_bindings`（**一个字都没动**）| (project_id, module) |
| 签发链（交付物签发）| `project_issuance_matrix_bindings`（本迁移新建）| (project_id, doc_type, version_purpose) |

⚠️ 批准链那张表**不动** ⇒ ⇒ ⇒ 记录送审 / 待办 / 批准人推导**零风险**
⇒ ⇒ ⇒ 这是拆表的理由（不是顺手重构）。

## 为什么**不**给旧表加列就完事

旧表的 `module` 语义是**业务模块**（RECORD / STREAM / EQUIP / CHANGE_NOTICE），
而签发矩阵要按**交付物类型**（`CALCULATION_BOOK` / `EQUIP_LIST` / …）分
⇒ ⇒ ⇒ 加列会让 `module` 同时承担两种语义 ⇒ ⇒ ⇒ 「一个项目一个模块一张矩阵」
这条旧不变量被打破 ⇒ ⇒ ⇒ 批准链的解析（`resolve_project_matrix`）会**多行**
⇒ ⇒ ⇒ `scalar_one_or_none()` 抛 `MultipleResultsFound` ⇒ ⇒ ⇒ 记录送审 500。
⇒ ⇒ ⇒ 所以是**新表**，不是旧表加列。

## 数据

⚠️ **本迁移不搬任何存量行** —— 新表是新概念，存量项目**一张签发矩阵都还没有**
⇒ ⇒ ⇒ **存量项目签得出交付物**（签发链三级解析的第三级）：
**惰性建**内置默认模板（SPEC §2.4「版本目的 → 默认签署矩阵」· 固定名 ⇒ 全局
只有一份）+ 建项目绑定行 ⇒ ⇒ ⇒ 「谁该签这一步」永远**有且只有一个答案**
⇒ ⇒ ⇒ 迁移**不搬存量行**是**安全的**（不是「存量被卡住」）。

⚠️ 签发链的解析顺序（`DeliverableService._resolve_issue_matrix`）：

| 级 | 来源 |
|---|---|
| ① | 项目**签发绑定**（本表）· 人工配置优先 |
| ② | 交付物自带矩阵，**且**它的 `version_purpose` **恰好等于**本次目的 |
| ③ | **内置默认模板**（惰性建 + 建本表绑定行）|

⇒ ⇒ ⇒ 三级都落在**目的恰好相等**的矩阵上 ⇒ ⇒ ⇒ 逐值相等闸
（409 `DELIVERABLE_MATRIX_PURPOSE_MISMATCH`）**拦不下存量数据**
⇒ ⇒ ⇒ 迁移**不需要**先补数据。

## Revision

`revision = p10_030`，`down_revision = p10_029`（词表归一迁移 · 批 2 Task 2）。

⚠️ **编号说明**：本迁移（批 2 Task 2b 的新表）**先落**，而 Task 2 的**数据
归一**迁移占了 `p10_029` ⇒ ⇒ ⇒ 为保持**单一 head 链**（`p10_028 → p10_029 →
p10_030`），本迁移的 `down_revision` 指向 `p10_029`（不是 `p10_028`）。
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "p10_030"
down_revision = "p10_029"
branch_labels = None
depends_on = None

_TABLE = "project_issuance_matrix_bindings"


def upgrade() -> None:
    """建表 + 两列索引 + 唯一约束（**与 ORM 逐字一致**）。"""
    op.create_table(
        _TABLE,
        # ⚠️ 与 ORM 声明逐字一致（app/models/deliverable.py
        # `ProjectIssuanceMatrixBinding`）—— 不一致时 `alembic check` 报漂移，
        # 而漂移是**绿灯看不见**的那一类（CLAUDE.md 漂移盲区：缺表会红，
        # 漂移会绿）。
        sa.Column("binding_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("doc_type", sa.String(length=30), nullable=False),
        sa.Column("version_purpose", sa.String(length=40), nullable=False),
        sa.Column("matrix_id", sa.Uuid(), nullable=False),
        # TimestampMixin 三列（app/models/mixins.py:35-41）
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.project_id"],
            name=op.f("fk_project_issuance_matrix_bindings_project_id_projects"),
        ),
        sa.ForeignKeyConstraint(
            ["matrix_id"],
            ["signature_matrices.matrix_id"],
            name=op.f(
                "fk_project_issuance_matrix_bindings_matrix_id_signature_matrices"
            ),
        ),
        sa.PrimaryKeyConstraint("binding_id", name=op.f("pk_project_issuance_matrix_bindings")),
        # ⚠️ 唯一约束名 = ORM 里显式写的那个 ⇒ 两边**逐字一致**
        # （命名约定 `uq_%(table_name)s_%(column_0_name)s` 只覆盖单列）。
        sa.UniqueConstraint(
            "project_id",
            "doc_type",
            "version_purpose",
            name="uq_project_issuance_matrix_bindings_project_doc_type_purpose",
        ),
    )
    op.create_index(
        "ix_project_issuance_matrix_bindings_project_id",
        _TABLE,
        ["project_id"],
        if_not_exists=True,
    )
    op.create_index(
        "ix_project_issuance_matrix_bindings_matrix_id",
        _TABLE,
        ["matrix_id"],
        if_not_exists=True,
    )


def downgrade() -> None:
    """删表（连带索引与约束）。

    ⚠️ 降级后**签发链没有绑定表** ⇒ ⇒ ⇒ `resolve_issuance_matrix` 恒返回
    `None` ⇒ ⇒ ⇒ 签发链退化成「交付物自带矩阵 + 内置默认模板」两级
    ⇒ ⇒ ⇒ 人工配置的签发矩阵**丢失**（降级的固有代价，不在降级路径里修）。
    """
    op.drop_index(
        "ix_project_issuance_matrix_bindings_matrix_id",
        table_name=_TABLE,
        if_exists=True,
    )
    op.drop_index(
        "ix_project_issuance_matrix_bindings_project_id",
        table_name=_TABLE,
        if_exists=True,
    )
    op.drop_table(_TABLE, if_exists=True)
