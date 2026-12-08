"""p10_015 的断言 —— 计算结果表的**基准大气压快照列**（批 Q · TODO-269）。

## 为什么这条迁移要**运行时**钉住（CLAUDE.md 的「漂移盲区」）

单测是**内存 SQLite 从 ORM metadata 建表** ⇒ ⇒ ⇒ **根本不碰迁移**
⇒ ⇒ ⇒ 一条写错的迁移（用了 alembic 不存在的 API / 列名拼错）
**照样全绿** ⇒ ⇒ ⇒ 只有**真跑一次**才看得见。

⇒ ⇒ ⇒ 这里既有**静态**断言（AST 看 `op.add_column` 的真实调用），
也有**运行时**断言（用假 `op` 真调 `upgrade()` / `downgrade()`）
⇒ ⇒ ⇒ 任何不存在的 API 都会在调用那一刻抛 `AttributeError`。

## 四条设计约束

1. **两列可空**（`nullable=True`）⇒ ⇒ ⇒ 存量行**行为不变**；
2. **两张表都加**（`psychro_results` + `cooling_tower_results`）⇒ ⇒ ⇒
   同一族结果表口径必须一致（用户裁决「同批加列」）；
3. **列注释必须与 ORM `comment=` 逐字相同** ⇒ ⇒ ⇒ `alembic check`
   **不比注释** ⇒ ⇒ ⇒ 只能自己写棘轮比对；
4. **回填不在迁移里** ⇒ ⇒ ⇒ 迁移**不得** import app 代码。
"""

from __future__ import annotations

import ast
from pathlib import Path

from app.models.calc import CoolingTowerResult, PsychroResult

MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "p10_015_calc_results_atmosphere_pa.py"
)

TABLES = ("psychro_results", "cooling_tower_results")

MODELS = (PsychroResult, CoolingTowerResult)


# ---------------------------------------------------------------------------
# ORM 侧
# ---------------------------------------------------------------------------


def test_orm_has_the_snapshot_column_on_both_tables():
    """⚠️ 两张表**都要有**这一列（否则同项目两个基准 ⇒ 口径分裂）。"""
    assert "atmosphere_pa" in PsychroResult.__table__.c.keys()
    assert "atmosphere_pa" in CoolingTowerResult.__table__.c.keys()


def test_orm_snapshot_columns_are_nullable():
    """⚠️ **可空** ⇒ ⇒ ⇒ 存量行迁移后行为不变（见模块 docstring 第 1 条）。"""
    for model in MODELS:
        assert model.__table__.c["atmosphere_pa"].nullable is True, model.__tablename__


def test_orm_snapshot_column_is_float():
    """⚠️ 类型是 Float（Pa）⇒ ⇒ ⇒ 不是字符串、不是整数百分比。"""
    from sqlalchemy import Float

    for model in MODELS:
        col = model.__table__.c["atmosphere_pa"]
        assert isinstance(col.type, Float), model.__tablename__


def test_orm_snapshot_columns_have_a_comment():
    """⚠️ 列注释不许为空（DB 元数据不许「没说话」）。"""
    for model in MODELS:
        assert model.__table__.c["atmosphere_pa"].comment, model.__tablename__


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
        # 普通赋值 `X = ...`
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                continue
        # 带注解的赋值 `X: T = ...`
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            try:
                out[node.target.id] = ast.literal_eval(node.value)
            except ValueError:
                continue
    return out


def test_migration_revision_chain():
    """revision = p10_015，down_revision = p10_014（批 M 的尾）。"""
    values = _constants()
    assert values["revision"] == "p10_015"
    assert values["down_revision"] == "p10_014"


def test_migration_covers_both_tables():
    """⚠️ **两张表同批**（用户裁决）⇒ ⇒ ⇒ 清单必须正好是这两张。"""
    assert set(_constants()["_TABLES"]) == set(TABLES)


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


def test_migration_does_not_backfill_inside_the_migration():
    """⚠️ **回填不在迁移里**（迁移不能 import app 代码 ⇒ 老库重跑会变）。

    ⇒ ⇒ ⇒ 回填是**独立脚本**（`scripts/backfill_calc_results_atmosphere_pa.py`）。
    """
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

    spec = importlib.util.spec_from_file_location("p10_015_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_migration_upgrade_is_executable():
    """⚠️ `upgrade()` **必须真能跑完** ⇒ ⇒ ⇒ 否则真库上直接 AttributeError。

    变异自证：把 `sa.Column` 改回 `op.Column` ⇒ ⇒ ⇒ 本用例**红**。
    """
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake

    module.upgrade()

    assert {t for t, _, _ in fake.added} == set(TABLES)
    assert {c for _, c, _ in fake.added} == {"atmosphere_pa"}
    # ⚠️ **列必须可空**（存量行行为不变 ⇒ 见模块 docstring 第 1 条）
    for _, _, column in fake.added:
        assert column.nullable is True
    # 两条列注释
    assert sum(1 for s in fake.statements if "COMMENT ON COLUMN" in s) == 2


def test_migration_downgrade_is_executable():
    """⚠️ `downgrade()` 也必须真能跑完（否则回滚路径一用就炸）。"""
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake

    module.downgrade()

    assert set(fake.dropped) == {(t, "atmosphere_pa") for t in TABLES}


def test_migration_column_comments_match_orm_verbatim():
    """⚠️ `alembic check` **不比列注释** ⇒ ⇒ ⇒ 注释漂了它不会报
    ⇒ ⇒ ⇒ 必须自己比对（迁移里的注释 ↔ ORM 的 `comment=`）。

    两边都要**逐字相同** ⇒ ⇒ ⇒ 否则 DB 元数据与 ORM 漂移。
    """
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake
    module.upgrade()

    statements = " ".join(fake.statements)
    for model in MODELS:
        orm_comment = model.__table__.c["atmosphere_pa"].comment
        assert orm_comment, f"{model.__tablename__} 的 ORM 侧没有 comment="
        assert orm_comment in statements, (
            f"{model.__tablename__} 的迁移注释与 ORM 不一致：{orm_comment!r}"
        )
