"""p10_016 的断言 —— TODO-271：Merkel 入参列 + 基准来源列（批 S2j）。

## 为什么这条迁移要**运行时**钉住（CLAUDE.md 的「漂移盲区」）

单测是**内存 SQLite 从 ORM metadata 建表** ⇒ ⇒ ⇒ **根本不碰迁移**
⇒ ⇒ ⇒ 一条写错的迁移（用了 alembic 不存在的 API / 列名拼错）
**照样全绿** ⇒ ⇒ ⇒ 只有**真跑一次**才看得见。

⇒ ⇒ ⇒ 这里既有**静态**断言（AST 看 `op.add_column` 的真实调用），
也有**运行时**断言（用假 `op` 真调 `upgrade()` / `downgrade()`）。

## 四条设计约束

1. **列可空**（`nullable=True`）⇒ ⇒ ⇒ 存量行**行为不变**；
2. **Merkel 入参只在 `cooling_tower_results`**（`psychro_results` 不做
   Merkel ⇒ 加了就是永远为 NULL 的死列）；
3. **`atmosphere_source` 两张表都加**（用户裁决 D3-甲 ⇒ 口径一致）；
4. **列注释必须与 ORM `comment=` 逐字相同** ⇒ ⇒ ⇒ `alembic check`
   **不比注释** ⇒ ⇒ ⇒ 只能自己写棘轮比对。
"""

from __future__ import annotations

import ast
from pathlib import Path

from app.models.calc import CoolingTowerResult, PsychroResult

MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "p10_016_merkel_inputs_atmosphere_source.py"
)

#: Merkel 的 4 个入参列（只在 `cooling_tower_results`）。
MERKEL_COLUMNS = (
    "merkel_t1_c",
    "merkel_t2_c",
    "merkel_ia_kj_kg",
    "merkel_l_g_ratio",
)

#: 基准来源列（两张表都有）。
SOURCE_COLUMN = "atmosphere_source"

TABLES = ("psychro_results", "cooling_tower_results")

MODELS = (PsychroResult, CoolingTowerResult)


# ---------------------------------------------------------------------------
# ORM 侧
# ---------------------------------------------------------------------------


def test_orm_has_the_merkel_input_columns_on_cooling_tower_only():
    """⚠️ Merkel 入参**只在** `cooling_tower_results`（psychro 不做 Merkel）。"""
    for name in MERKEL_COLUMNS:
        assert name in CoolingTowerResult.__table__.c.keys(), name
        assert name not in PsychroResult.__table__.c.keys(), name


def test_orm_has_the_source_column_on_both_tables():
    """⚠️ 两张表**都要有** `atmosphere_source`（用户裁决 D3-甲）。"""
    for model in MODELS:
        assert SOURCE_COLUMN in model.__table__.c.keys(), model.__tablename__


def test_orm_new_columns_are_nullable():
    """⚠️ **可空** ⇒ ⇒ ⇒ 存量行迁移后行为不变。"""
    for name in MERKEL_COLUMNS:
        assert CoolingTowerResult.__table__.c[name].nullable is True, name
    for model in MODELS:
        assert model.__table__.c[SOURCE_COLUMN].nullable is True, model.__tablename__


def test_orm_merkel_columns_are_float_and_source_is_string():
    """⚠️ 类型钉死（入参是 Float · 来源是 String(16)）。"""
    from sqlalchemy import Float, String

    for name in MERKEL_COLUMNS:
        col = CoolingTowerResult.__table__.c[name]
        assert isinstance(col.type, Float), name
    for model in MODELS:
        col = model.__table__.c[SOURCE_COLUMN]
        assert isinstance(col.type, String), model.__tablename__
        assert col.type.length == 16, model.__tablename__


def test_orm_new_columns_have_a_comment():
    """⚠️ 列注释不许为空（DB 元数据不许「没说话」）。"""
    for name in MERKEL_COLUMNS:
        assert CoolingTowerResult.__table__.c[name].comment, name
    for model in MODELS:
        assert model.__table__.c[SOURCE_COLUMN].comment, model.__tablename__


# ---------------------------------------------------------------------------
# 迁移文件本身
# ---------------------------------------------------------------------------


def _migration_tree() -> ast.Module:
    assert MIGRATION.exists(), f"迁移文件不存在：{MIGRATION}"
    return ast.parse(MIGRATION.read_text(encoding="utf-8"), filename=str(MIGRATION))


def _constants() -> dict[str, object]:
    tree = _migration_tree()
    out: dict[str, object] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                continue
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            try:
                out[node.target.id] = ast.literal_eval(node.value)
            except ValueError:
                continue
    return out


def test_migration_revision_chain():
    """revision = p10_016，down_revision = p10_015（批 Q 的尾）。"""
    values = _constants()
    assert values["revision"] == "p10_016"
    assert values["down_revision"] == "p10_015"


def test_migration_uses_sa_column_not_op_column():
    """⚠️ **列构造器只能是 `sa.Column`**（`op` 上没有 `Column`）。

    ⚠️ **走 AST 而不是 grep** ⇒ ⇒ ⇒ 否则迁移里的**注释**写着「`op.Column`
    会炸」也会被判红（自己骂自己）。
    """
    tree = _migration_tree()
    offenders = [
        node.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and node.attr == "Column"
        and isinstance(node.value, ast.Name)
        and node.value.id == "op"
    ]
    assert not offenders, "alembic 的 `op` 没有 `Column` ⇒ 迁移必炸"


def test_migration_does_not_import_app_code():
    """⚠️ **回填不在迁移里**（迁移不能 import app 代码 ⇒ 老库重跑会变）。"""
    tree = _migration_tree()
    imported: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module or "")
    assert not [name for name in imported if name.split(".")[0] == "app"], imported


# ---------------------------------------------------------------------------
# ⚠️ **运行时**钉住：迁移必须**真的能跑**
# ---------------------------------------------------------------------------


class _FakeOp:
    """录参数的假 `op`（**真调**列构造器 ⇒ 不存在的 API 会当场炸）。"""

    def __init__(self) -> None:
        self.added: list[tuple[str, str, object]] = []
        self.dropped: list[tuple[str, str]] = []
        self.statements: list[str] = []

    def add_column(self, table, column) -> None:  # noqa: ANN001
        self.added.append((table, column.name, column))

    def drop_column(self, table, column) -> None:  # noqa: ANN001
        self.dropped.append((table, column))

    def execute(self, statement) -> None:  # noqa: ANN001
        self.statements.append(str(statement))


def _load_migration_module():
    """按**文件路径**加载迁移模块（迁移目录不是包 ⇒ 不能直接 import）。"""
    import importlib.util

    spec = importlib.util.spec_from_file_location("p10_016_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_migration_upgrade_is_executable():
    """⚠️ `upgrade()` **必须真能跑完** ⇒ ⇒ ⇒ 否则真库上直接 AttributeError。"""
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake

    module.upgrade()

    added = {(t, c) for t, c, _ in fake.added}
    for name in MERKEL_COLUMNS:
        assert ("cooling_tower_results", name) in added, name
    for table in TABLES:
        assert (table, SOURCE_COLUMN) in added, table
    # ⚠️ **列必须可空**（存量行行为不变）
    for _, _, column in fake.added:
        assert column.nullable is True
    # ⚠️ **列注释条数** = 4（merkel）+ 2（source）
    assert sum(1 for s in fake.statements if "COMMENT ON COLUMN" in s) == 6


def test_migration_downgrade_is_executable():
    """⚠️ `downgrade()` 也必须真能跑完（否则回滚路径一用就炸）。"""
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake

    module.downgrade()

    dropped = set(fake.dropped)
    for name in MERKEL_COLUMNS:
        assert ("cooling_tower_results", name) in dropped, name
    for table in TABLES:
        assert (table, SOURCE_COLUMN) in dropped, table


def test_migration_column_comments_match_orm_verbatim():
    """⚠️ `alembic check` **不比列注释** ⇒ ⇒ ⇒ 注释漂了它不会报
    ⇒ ⇒ ⇒ 必须自己比对（迁移里的注释 ↔ ORM 的 `comment=`）。"""
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake
    module.upgrade()

    statements = " ".join(fake.statements)
    for name in MERKEL_COLUMNS:
        orm_comment = CoolingTowerResult.__table__.c[name].comment
        assert orm_comment, f"{name} 的 ORM 侧没有 comment="
        assert orm_comment in statements, (
            f"{name} 的迁移注释与 ORM 不一致：{orm_comment!r}"
        )
    for model in MODELS:
        orm_comment = model.__table__.c[SOURCE_COLUMN].comment
        assert orm_comment, f"{model.__tablename__} 的 ORM 侧没有 comment="
        assert orm_comment in statements, (
            f"{model.__tablename__} 的迁移注释与 ORM 不一致：{orm_comment!r}"
        )
