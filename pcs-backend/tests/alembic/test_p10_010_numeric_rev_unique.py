"""p10_010 的 schema 断言 —— 「同一交付物内**数字 rev** 唯一」（TODO-254）。

⚠️ 迁移与 ORM 漂移时，**单测照绿、真库会炸**（CLAUDE.md 漂移盲区）。
本文件断言的是**元数据与迁移产物一致**，不是运行时行为。

## 为什么是「部分」唯一索引（不是整串 `(deliverable_id, rev)`）

两条独立理由，见 `alembic/versions/p10_010_deliverable_versions_numeric_rev_unique.py`
的 docstring：

① **外部标准 EPP-0038-COR-EN**（Worley Parsons《Revision Sequence Standard》）：
   数字版严格 +1（⇒ 数字 rev 唯一是标准自己的不变量）· 但到 Rev 0 时
   **A/B/C 被删出 revision history**（⇒ 字母版允许重复）。
② **用户裁决**（2026-12-07）：同一交付物内字母 rev 可重复（A1、A2 等）。

⇒ ⇒ ⇒ 谓词必须是「rev **整串**是纯数字」⇒ ⇒ ⇒ `^[0-9]+$`，
**不能用 `^[0-9]`**（否则复合 rev `0A` / `1A` 会被误当数字版）。
"""
from __future__ import annotations

import ast
from pathlib import Path

import app.models  # noqa: F401  触发全部 model 注册
from app.models.deliverable import DeliverableVersion

MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "p10_010_deliverable_versions_numeric_rev_unique.py"
)

INDEX = "uq_deliverable_versions_numeric_rev"


# ---------------------------------------------------------------------------
# ORM 侧
# ---------------------------------------------------------------------------


def _index():
    idxs = {i.name: i for i in DeliverableVersion.__table__.indexes}
    assert INDEX in idxs, f"ORM 侧缺索引 {INDEX}，现有：{sorted(idxs)}"
    return idxs[INDEX]


def test_orm_declares_numeric_rev_unique_index():
    """ORM 侧声明了这条**部分唯一索引**，且是 unique。"""
    idx = _index()
    assert idx.unique is True, "必须是唯一索引（普通索引挡不住重复 rev）"


def test_index_covers_exactly_deliverable_id_and_rev():
    """索引列**恰好**是 (deliverable_id, rev) —— 多一列少一列都不对。

    少一列 ⇒ 跨交付物也会互撞（那是「全局 rev 唯一」，与业务无关）；
    多一列 ⇒ rev 不进索引 ⇒ 约束形同虚设。
    """
    idx = _index()
    assert [c.name for c in idx.columns] == ["deliverable_id", "rev"]


def test_orm_predicate_is_whole_string_numeric():
    """谓词必须是**整串**纯数字 ⇒ 复合 rev（`0A` / `1A` / `AR`）**放行**。

    ⚠️ 用 `^[0-9]` 就会把 `0A` 当成数字版 ⇒ ⇒ ⇒ 而 `0A` 是标准
    （EPP-0038）的合法 rev（Re-issued for Inter-Discipline Check）
    ⇒ ⇒ ⇒ 那样会误伤合法业务。
    """
    idx = _index()
    pg = str(idx.dialect_options["postgresql"].get("where"))
    assert pg == "rev ~ '^[0-9]+$'", f"PG 谓词不是「整串纯数字」：{pg!r}"
    assert pg.startswith("rev ~ '^[0-9]+$'"), "复合 rev 会被误判成数字版"


def test_orm_declares_sqlite_predicate_too():
    """⚠️ **必须同时给 `sqlite_where`** —— 否则单测库比真库严。

    只写 `postgresql_where` 时 SQLite 上生成的是**无谓词**的唯一索引
    ⇒ ⇒ ⇒ 字母 rev（`A` / `A1`）在单测库里也会互撞 ⇒ ⇒ ⇒ 假故障。
    （照抄 `app/models/report.py` 的教训。）
    """
    idx = _index()
    sqlite_where = idx.dialect_options["sqlite"].get("where")
    assert sqlite_where is not None, "缺 sqlite_where ⇒ 单测库比真库严"
    text = str(sqlite_where)
    assert "GLOB" in text, f"SQLite 谓词应排除非数字字符：{text!r}"


def test_sqlite_predicate_matches_postgres_semantics():
    """SQLite 谓词与 PG 谓词**语义一致**（同样只拦纯数字 rev）。

    ⚠️ 用 GLOB 只判首字符（`'[0-9]*'`）会把 `1abc` 也当成数字版
    ⇒ ⇒ ⇒ 与 PG 的 `^[0-9]+$` **不等价** ⇒ ⇒ ⇒ 单测库与真库分叉。
    """
    idx = _index()
    sqlite_where = str(idx.dialect_options["sqlite"].get("where"))
    assert "NOT GLOB" in sqlite_where, f"SQLite 谓词没排除非数字字符：{sqlite_where!r}"
    assert "'*[^0-9]*'" in sqlite_where, (
        f"SQLite 谓词必须排除含非数字字符的 rev：{sqlite_where!r}"
    )


# ---------------------------------------------------------------------------
# 迁移文件本身
# ---------------------------------------------------------------------------


def _migration_tree() -> ast.Module:
    assert MIGRATION.exists(), f"迁移文件不存在：{MIGRATION}"
    return ast.parse(MIGRATION.read_text(encoding="utf-8"), filename=str(MIGRATION))


def test_migration_revision_chain():
    """revision = p10_010，down_revision = p10_009（当前 head）。"""
    tree = _migration_tree()
    values: dict[str, ast.expr] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            values[node.targets[0].id] = node.value
    assert ast.literal_eval(values["revision"]) == "p10_010"
    assert ast.literal_eval(values["down_revision"]) == "p10_009"


def test_migration_creates_the_same_index_as_the_orm():
    """迁移创建的索引**名与列**跟 ORM 一致 ⇒ `alembic check` 不报漂移。"""
    tree = _migration_tree()
    consts: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                consts[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                continue
    assert consts.get("_INDEX") == INDEX, "迁移里的索引名必须与 ORM 一致"
    assert consts.get("_TABLE") == "deliverable_versions", "迁移里的表名必须与 ORM 一致"

    src = MIGRATION.read_text(encoding="utf-8")
    assert "CREATE UNIQUE INDEX IF NOT EXISTS {_INDEX}" in src, (
        "迁移必须用 `CREATE UNIQUE INDEX IF NOT EXISTS`（幂等 ⇒ 过幂等检查）"
    )
    assert "ON {_TABLE} (deliverable_id, rev)" in src, (
        "索引列必须恰好是 (deliverable_id, rev)"
    )


def test_migration_predicate_is_whole_string_numeric():
    """迁移里的谓词与 ORM 逐字一致 ⇒ 两边语义不会漂移。"""
    src = MIGRATION.read_text(encoding="utf-8")
    assert "rev ~ '^[0-9]+$'" in src, "迁移谓词必须是「整串纯数字」"


def test_migration_refuses_to_silently_delete_duplicate_rows():
    """⚠️ 有重复数字 rev ⇒ **响亮失败**，不许静默删（重复版本行是业务数据）。"""
    src = MIGRATION.read_text(encoding="utf-8")
    assert "RAISE EXCEPTION" in src, "重复行必须响亮失败"
    assert "HAVING count(*) > 1" in src, "必须先查重再建索引"
    # ⚠️ 只查**破坏性 SQL** —— 迁移 docstring 里引用的标准原文
    # 「…are **deleted** from the revision history」含 "deleted" ⇒ 不能裸查 "DELETE"
    assert "DELETE FROM" not in src.upper(), "迁移里不许删业务数据"
    assert "DROP TABLE" not in src.upper(), "迁移里不许删表"


def test_migration_is_idempotent():
    """`IF NOT EXISTS` / `DROP INDEX IF EXISTS` ⇒ 重跑不炸。"""
    src = MIGRATION.read_text(encoding="utf-8")
    assert "CREATE UNIQUE INDEX IF NOT EXISTS" in src
    assert "DROP INDEX IF EXISTS" in src


def test_migration_cites_the_standard():
    """⚠️ 迁移 docstring 必须引用外部标准（EPP-0038-COR-EN）。

    这条索引的形状（**只**约束数字 rev）**不是**拍脑袋 ⇒ ⇒ ⇒ 依据写进
    迁移 ⇒ ⇒ ⇒ 将来有人想改成整串唯一约束时**看得见为什么不能**。
    """
    src = MIGRATION.read_text(encoding="utf-8")
    assert "EPP-0038-COR-EN" in src, "迁移必须引用 EPP-0038-COR-EN"
    assert "Revision Sequence Standard" in src
