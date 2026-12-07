"""p10_012 的断言 —— 版本序列三处落地（批 I · TODO-255 / 256 / 257）。

## 为什么这条迁移的**数据段**比它的 DDL 段更要紧

批 I 让 `projects.version_sequence_allowed_purposes` **开始有消费者**
（不在列表里的版本目的 ⇒ 409）⇒ ⇒ ⇒ 而这一列存的是**旧词表**
（`DRAFT` / `PUBLISHED` / `CHANGE_NOTICE`）⇒ ⇒ ⇒ **不订正的话**，
**所有历史项目的每一次签发都会被拒**。

⇒ ⇒ ⇒ 迁移必须把**含有旧词表元素**的列表**整体置 NULL**（= 不限制）
⇒ ⇒ ⇒ 且这份词表必须与 `app/schemas/deliverable_write.py` 的 **13 值逐字相同**
⇒ ⇒ ⇒ 否则「置 NULL」会漏掉某个词表 ⇒ ⇒ ⇒ 历史项目**继续**被拒。

## 三条断言（缺一条 ⇒ 迁移可能「看着对」）

1. **词表逐字一致**（迁移常量 ↔ schema 的 `VersionPurpose`）；
2. **三列 DDL 齐全**（AST 看 `op.add_column` 的真实调用，不看 docstring）；
3. **数据段真的存在**（`SET ... = NULL` 的 UPDATE）⇒ ⇒ ⇒ 只加列不订正数据
   ⇒ ⇒ ⇒ 历史项目全被拒而**迁移照样绿**。
"""
from __future__ import annotations

import ast
import typing
from pathlib import Path

from app.models.deliverable import Deliverable
from app.models.project import Project
from app.schemas.deliverable_write import VersionPurpose

MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "p10_012_version_sequence_config_and_description.py"
)

#: 旧词表（批 I 之前 `projects.version_sequence_allowed_purposes` 里的值）
LEGACY_VOCABULARY = {"DRAFT", "PUBLISHED", "CHANGE_NOTICE"}


# ---------------------------------------------------------------------------
# ORM 侧
# ---------------------------------------------------------------------------


def test_orm_has_the_three_new_columns():
    assert "version_sequence_special_suffixes" in Project.__table__.c
    assert "version_description" in Deliverable.__table__.c
    assert "void_note" in Deliverable.__table__.c


def test_orm_version_description_is_200_chars():
    """⚠️ 列宽 **200** ⇒ 迁移与 ORM 必须一致（否则「超长」在真库上 500）。"""
    column = Deliverable.__table__.c.version_description
    assert column.type.length == 200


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
    assert values["revision"] == "p10_012"
    assert values["down_revision"] == "p10_011"


def test_migration_vocabulary_matches_schema_verbatim():
    """⚠️ 迁移里的 13 值词表必须与 schema 的 `VersionPurpose` **逐字相同**。

    不一致 ⇒ 「置 NULL」漏词 ⇒ ⇒ ⇒ 历史项目**继续**被 409 拒。
    """
    values = _constants()
    migration_purposes = tuple(values["VERSION_PURPOSES"])
    schema_purposes = typing.get_args(VersionPurpose)
    assert migration_purposes == schema_purposes, (
        f"迁移词表 {migration_purposes} ≠ schema 词表 {schema_purposes}"
    )


def test_migration_vocabulary_excludes_the_legacy_one():
    """⚠️ 旧词表**必须**不在 13 值里（否则旧值会被当成合法值留下）。"""
    purposes = set(_constants()["VERSION_PURPOSES"])
    assert purposes.isdisjoint(LEGACY_VOCABULARY)


def _column_name(arg: ast.expr) -> str:
    """从 `op.Column("x", …)` / `"x"` 两种写法里取出列名。"""
    if isinstance(arg, ast.Constant):
        return str(arg.value)
    if isinstance(arg, ast.Call) and arg.args:
        first = arg.args[0]
        if isinstance(first, ast.Constant):
            return str(first.value)
    return ""


def _add_column_calls() -> list[tuple[str, str]]:
    """迁移里 `op.add_column` 的（表名, 列名）（只看 AST ⇒ 不被 docstring 骗）。"""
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
    """⚠️ 三列齐全，且**不多**加（多加 = 漂移）。"""
    assert set(_add_column_calls()) == {
        ("projects", "version_sequence_special_suffixes"),
        ("deliverables", "version_description"),
        ("deliverables", "void_note"),
    }


def test_migration_has_the_data_fix():
    """⚠️ **数据段必须存在**：旧词表 ⇒ 置 NULL（= 不限制）。

    只加列不订正 ⇒ 历史项目的每一次签发都被 409 拒，而迁移照样绿。
    """
    src = MIGRATION.read_text(encoding="utf-8")
    assert "version_sequence_allowed_purposes = NULL" in src
    assert "jsonb_array_elements_text" in src, (
        "必须**逐元素**检查是否含旧词表（不是整列一刀切）"
    )


def test_migration_downgrade_drops_the_three_columns():
    tree = _migration_tree()
    dropped: set[tuple[str, str]] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "drop_column"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "op"
        ):
            table = node.args[0].value if node.args else ""
            column = _column_name(node.args[1]) if len(node.args) > 1 else ""
            dropped.add((table, column))
    assert dropped == {
        ("deliverables", "void_note"),
        ("deliverables", "version_description"),
        ("projects", "version_sequence_special_suffixes"),
    }


def test_migration_docstring_cites_the_spec():
    src = MIGRATION.read_text(encoding="utf-8")
    assert "SUP-004" in src
    assert "TODO-255" in src


# ---------------------------------------------------------------------------
# ⚠️ **运行时**钉住：迁移必须**真的能跑**
# ---------------------------------------------------------------------------
#
# ⚠️ **为什么 AST 断言不够**（2026-12-08 实测踩到）：
# 本文件上面那些断言全是**静态**的（读源码 / 走 AST）⇒ ⇒ ⇒ 它们**看不见**
# 「用了 alembic **不存在**的 API」⇒ ⇒ ⇒ 本迁移第一版写的是 `op.Column(...)`
# ⇒ ⇒ ⇒ **`op` 上根本没有 `Column`**（列构造器是 `sa.Column`）
# ⇒ ⇒ ⇒ 真库上 `alembic upgrade head` 直接 **AttributeError**
# ⇒ ⇒ ⇒ 而**单测照绿** ⇒ ⇒ ⇒ 因为单测是**内存 SQLite 从 ORM metadata 建表**
# ⇒ ⇒ ⇒ **根本不碰迁移** ⇒ ⇒ ⇒ 这正是 CLAUDE.md 说的「漂移盲区」。
#
# ⇒ ⇒ ⇒ 所以这里**把 `upgrade()` / `downgrade()` 真跑一遍**（用一个假 `op`
# 录参数）⇒ ⇒ ⇒ **任何不存在的 API 都会在调用那一刻抛 AttributeError**
# ⇒ ⇒ ⇒ 静态断言看不见的东西，这条能看见。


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

    spec = importlib.util.spec_from_file_location("p10_012_migration", MIGRATION)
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

    assert [(t, c) for t, c, _ in fake.added] == [
        ("projects", "version_sequence_special_suffixes"),
        ("deliverables", "version_description"),
        ("deliverables", "void_note"),
    ]
    # 数据订正段必须**真跑**（不是只在源码里写着）
    assert any(
        "version_sequence_allowed_purposes = NULL" in s for s in fake.statements
    ), fake.statements
    # 三条列注释（与 ORM 的 `comment=` 逐字相同 ⇒ DB 元数据不漂）
    assert sum(1 for s in fake.statements if "COMMENT ON COLUMN" in s) == 3


def test_migration_downgrade_is_executable():
    """⚠️ `downgrade()` 也必须真能跑完（否则回滚路径一用就炸）。"""
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake

    module.downgrade()

    assert set(fake.dropped) == {
        ("deliverables", "void_note"),
        ("deliverables", "version_description"),
        ("projects", "version_sequence_special_suffixes"),
    }


def test_migration_uses_sa_column_not_op_column():
    """⚠️ **列构造器只能是 `sa.Column`**（`op` 上没有 `Column`）。

    ⚠️ 这条是**静态**的（快、报错直白）⇒ ⇒ ⇒ 真正的判据是上面那条
    **运行时**用例 ⇒ ⇒ ⇒ 两条并存：一条给人看，一条给机器看。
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
