"""p10_011 的断言 —— `deliverables.current_rev` 的**列注释**改成实际词表
（TODO-255①）。

## 为什么一条「只改注释」的迁移也要棘轮

⚠️ **`alembic check` 不比列注释**（实测：ORM 注释改完 RC 0）
⇒ ⇒ ⇒ 只改 ORM 注释 ⇒ **DB 里仍在骗人**（DB 与 ORM 各说各话）
⇒ ⇒ ⇒ 必须有一条迁移把 DB 侧改过来。

⚠️ **三份副本必须逐字一致**：DB 列注释 · ORM 列注释 · 迁移常量
⇒ ⇒ ⇒ 否则「哪份是真的」又变成新问题。
"""
from __future__ import annotations

import ast
from pathlib import Path

import app.models  # noqa: F401  触发全部 model 注册
from app.models.deliverable import Deliverable

MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "p10_011_deliverable_current_rev_comment.py"
)

#: 历史迁移 `dd47298c9c38` 写下的那个**骗人**的词表
LYING_VOCABULARY = "A/B/0/1/AS-BUILT/X"


# ---------------------------------------------------------------------------
# ORM 侧
# ---------------------------------------------------------------------------


def test_orm_comment_states_the_actual_vocabulary():
    """ORM 列注释必须写**实际**词表（数字 rev），不许再列未实现的字母/复合 rev。"""
    comment = Deliverable.__table__.c.current_rev.comment or ""
    assert "数字 rev" in comment, f"ORM 注释没说明实际词表：{comment!r}"
    for unimplemented in ("AS-BUILT", "A/B/0/1"):
        assert unimplemented not in comment, (
            f"ORM 注释仍列着**尚未实现**的词表 {unimplemented!r}：{comment!r}"
        )


def test_orm_comment_is_not_the_lying_vocabulary():
    """旧注释（骗人的那个）不许复活。"""
    comment = Deliverable.__table__.c.current_rev.comment or ""
    assert comment != LYING_VOCABULARY, "ORM 注释退回了骗人的旧词表"


# ---------------------------------------------------------------------------
# 迁移文件本身
# ---------------------------------------------------------------------------


def _migration_tree() -> ast.Module:
    assert MIGRATION.exists(), f"迁移文件不存在：{MIGRATION}"
    return ast.parse(MIGRATION.read_text(encoding="utf-8"), filename=str(MIGRATION))


def _constants() -> dict[str, str]:
    tree = _migration_tree()
    out: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                continue
    return out


def test_migration_revision_chain():
    """revision = p10_011，down_revision = p10_010（批 G 的尾）。"""
    values = _constants()
    assert values["revision"] == "p10_011"
    assert values["down_revision"] == "p10_010"


def test_migration_comment_matches_orm_verbatim():
    """⚠️ 迁移里的注释常量必须与 **ORM 逐字相同** ⇒ ⇒ ⇒ DB 与 ORM 不分叉。"""
    values = _constants()
    orm_comment = Deliverable.__table__.c.current_rev.comment or ""
    assert values["_NEW_COMMENT"] == orm_comment, (
        f"迁移常量 {values['_NEW_COMMENT']!r} ≠ ORM 注释 {orm_comment!r}"
    )


def test_migration_downgrade_restores_the_old_comment():
    """降级常量必须**逐字**等于历史迁移写的那个（否则回滚后 DB 说法又变了）。"""
    values = _constants()
    assert values["_OLD_COMMENT"] == LYING_VOCABULARY


def _op_calls() -> set[str]:
    """迁移里**实际调用**的 `op.*` 方法名（只看 AST ⇒ 不被 docstring 骗）。"""
    tree = _migration_tree()
    names: set[str] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "op"
        ):
            names.add(node.func.attr)
    return names


def test_migration_only_touches_the_comment():
    """⚠️ 本迁移**只**改注释 ⇒ ⇒ ⇒ 不许 add/drop 列、不许 alter_column。

    ⚠️ `op.alter_column(..., existing_type=…)` 会顺带**重写列元数据**
    ⇒ ⇒ ⇒ 用纯元数据语句（`COMMENT ON COLUMN`）才是最小副作用。
    """
    calls = _op_calls()
    assert calls == {"execute"}, f"只改注释的迁移只许 op.execute，实际 {sorted(calls)}"


def test_migration_uses_comment_on_with_dollar_quoting():
    """⚠️ 必须用 `COMMENT ON COLUMN` + **dollar quoting**（注释里有单引号）。"""
    src = MIGRATION.read_text(encoding="utf-8")
    assert "COMMENT ON COLUMN" in src
    assert "$pcs$" in src, "注释文本含单引号 ⇒ 必须用 dollar quoting"


def test_migration_is_idempotent():
    """重复执行 ⇒ 只是把注释**设成同一个值** ⇒ ⇒ ⇒ 天然幂等。"""
    calls = _op_calls()
    assert "create_index" not in calls
    assert "drop_index" not in calls
    assert "create_table" not in calls
    assert "drop_table" not in calls


def test_migration_docstring_cites_the_spec():
    """⚠️ 迁移 docstring 必须点明依据（SUP-004 §3.1 是**目标**词表）。"""
    src = MIGRATION.read_text(encoding="utf-8")
    assert "SUP-004" in src
    assert "TODO-255" in src
