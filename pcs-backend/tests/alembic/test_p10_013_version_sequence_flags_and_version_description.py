"""p10_013 的断言 —— 版本序列配置三项 + `version_description` 改名（批 J）。

## 为什么这条迁移要**运行时**钉住（CLAUDE.md 的「漂移盲区」）

单测是**内存 SQLite 从 ORM metadata 建表** ⇒ ⇒ ⇒ **根本不碰迁移**
⇒ ⇒ ⇒ 一条写错的迁移（用了 alembic 不存在的 API / 列名拼错 / 忘了改名）
**照样全绿** ⇒ ⇒ ⇒ 只有**真跑一次**才看得见。

⇒ ⇒ ⇒ 这里既有**静态**断言（AST 看 `op.add_column` 的真实调用），
也有**运行时**断言（用假 `op` 真调 `upgrade()` / `downgrade()`）
⇒ ⇒ ⇒ 任何不存在的 API 都会在调用那一刻抛 `AttributeError`。

## 三条设计约束（迁移里必须成立）

1. **三列可空**（`nullable=True`）⇒ ⇒ ⇒ 存量行**行为不变**
   （若给 NOT NULL DEFAULT false ⇒ ⇒ ⇒ 竣工版/信息参考版会被**静默关掉**）；
2. **`RENAME COLUMN`**（不是「加列 + 拷 + 删」）⇒ ⇒ ⇒ 保数据、保类型；
3. **降级是同一个 `RENAME` 回去** ⇒ ⇒ ⇒ 数据**不丢**。
"""
from __future__ import annotations

import ast
from pathlib import Path

from app.models.deliverable import DeliverableVersion
from app.models.project import Project

MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "p10_013_version_sequence_flags_and_version_description.py"
)

NEW_COLUMNS = {
    "version_sequence_name",
    "version_sequence_enable_as_built",
    "version_sequence_enable_information_only",
}


# ---------------------------------------------------------------------------
# ORM 侧
# ---------------------------------------------------------------------------


def test_orm_has_the_three_new_project_columns():
    assert NEW_COLUMNS <= set(Project.__table__.c.keys())


def test_orm_new_columns_are_nullable():
    """⚠️ **可空** ⇒ ⇒ ⇒ 存量行迁移后行为不变（见模块 docstring 第 1 条）。"""
    for name in NEW_COLUMNS:
        assert Project.__table__.c[name].nullable is True, name


def test_orm_renamed_the_version_description_column():
    """⚠️ 改名（用户裁决 D-6）⇒ ⇒ ⇒ **旧列名不许残留**（残留 = 漂移）。"""
    columns = set(DeliverableVersion.__table__.c.keys())
    assert "version_description" in columns
    assert "description" not in columns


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
    return out


def test_migration_revision_chain():
    values = _constants()
    assert values["revision"] == "p10_013"
    assert values["down_revision"] == "p10_012"


def _column_name(arg: ast.expr) -> str:
    if isinstance(arg, ast.Constant):
        return str(arg.value)
    if isinstance(arg, ast.Call) and arg.args:
        first = arg.args[0]
        if isinstance(first, ast.Constant):
            return str(first.value)
    return ""


def _add_column_calls() -> list[tuple[str, str]]:
    tree = _migration_tree()
    out: list[tuple[str, str]] = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "add_column"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "op"
        ):
            table = node.args[0].value if node.args else ""
            column = _column_name(node.args[1]) if len(node.args) > 1 else ""
            out.append((table, column))
    return out


def test_migration_adds_exactly_the_three_columns():
    assert set(_add_column_calls()) == {("projects", name) for name in NEW_COLUMNS}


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

    spec = importlib.util.spec_from_file_location("p10_013_migration", MIGRATION)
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

    assert {t for t, _, _ in fake.added} == {"projects"}
    assert {c for _, c, _ in fake.added} == NEW_COLUMNS
    # ⚠️ **三列必须可空**（存量行行为不变 ⇒ 见模块 docstring 第 1 条）
    for _, _, column in fake.added:
        assert column.nullable is True
    # 改名必须**真的**发生（不是只在源码里写着）
    assert any(
        "RENAME COLUMN description TO version_description" in s
        for s in fake.statements
    ), fake.statements
    # 三条列注释（与 ORM 的 `comment=` 逐字相同 ⇒ DB 元数据不漂）
    assert sum(1 for s in fake.statements if "COMMENT ON COLUMN" in s) == 3


def test_migration_downgrade_is_executable():
    """⚠️ `downgrade()` 也必须真能跑完（否则回滚路径一用就炸）。

    ⚠️ 降级是**同一个 RENAME 回去** ⇒ ⇒ ⇒ 数据**不丢**。
    """
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake

    module.downgrade()

    assert {t for t, _ in fake.dropped} == {"projects"}
    assert {c for _, c in fake.dropped} == NEW_COLUMNS
    assert any(
        "RENAME COLUMN version_description TO description" in s
        for s in fake.statements
    ), fake.statements


def test_migration_column_comments_match_orm_verbatim():
    """⚠️ `alembic check` **不比列注释** ⇒ ⇒ ⇒ 注释漂了它不会报
    ⇒ ⇒ ⇒ 必须自己比对（迁移里的注释 ↔ ORM 的 `comment=`）。

    两条两边都要**逐字相同** ⇒ ⇒ ⇒ 否则 DB 元数据与 ORM 漂移。
    """
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake
    module.upgrade()

    statements = " ".join(fake.statements)
    for name in NEW_COLUMNS:
        orm_comment = Project.__table__.c[name].comment
        assert orm_comment, f"{name} 的 ORM 侧没有 comment="
        assert orm_comment in statements, f"{name} 的迁移注释与 ORM 不一致"
