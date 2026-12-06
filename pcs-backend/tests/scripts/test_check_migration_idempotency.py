"""F-P3-002 fix: 测试 check_migration_idempotency 脚本行为.

锁死:
1. 新批 p7_s2_* migration 必须有 if_not_exists/if_exists
2. 脚本对 p7_s1_* 老 migration 只 advisory (不阻断)
3. 故意漏 if_exists 的 migration 应被检测出
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT_PATH = (
    Path(__file__).resolve().parent.parent.parent
    / "scripts"
    / "check_migration_idempotency.py"
)


def _load_check_module(migrations_dir: Path):
    """动态加载脚本, 注入 MIGRATIONS_DIR."""
    spec = importlib.util.spec_from_file_location("check_migration_idempotency", SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.MIGRATIONS_DIR = migrations_dir
    return mod


def test_check_passes_current_p7_s2_migrations(capsys):
    """p7_* + p9_* 当前都已带 idempotency guard, 应通过."""
    real_dir = SCRIPT_PATH.parent.parent / "alembic" / "versions"
    mod = _load_check_module(real_dir)
    rc = mod.main()
    assert rc == 0, f"应通过, 实际 exit {rc}"
    # ⚠️ **必须同时断言「有输出」**：只断言退出码是不够的 ——
    # 2026-10-20 实测：把脚本的 `if __name__ == "__main__"` 入口块连带删掉时，
    # `python scripts/check_migration_idempotency.py` 依然 **exit 0 且零输出**
    # ⇒ 守门「没跑」却报「绿」—— 这正是本仓反复吃的亏（见 CLAUDE.md
    # 「测试前检查」里 alembic check 的 255 陷阱同一形状）。
    out = capsys.readouterr().out.strip()
    assert out.startswith("OK:"), f"守门没真的跑（无输出）: {out!r}"
    assert "migrations" in out, f"输出应报告检查了哪些迁移: {out!r}"


def test_covered_globs_include_every_migration_prefix():
    """⚠️ **每批新前缀必须进覆盖范围**（防「前缀白名单漏掉新一波」）。

    2026-10-20 实测：守门只扫 `p7_*.py` ⇒ `p9_001`~`p9_007` **7 个文件从未
    被检查**，其中 3 个共 17 处违规而守门每次都报 OK。
    ⇒ 本例断言「仓库里除已知遗留前缀外的每个迁移文件都落在 GLOBS 覆盖内」。
    遗留前缀显式列出并指向 TODO-063 ⇒ 新增一批前缀忘了加，会在这里红。
    """
    real_dir = SCRIPT_PATH.parent.parent / "alembic" / "versions"
    mod = _load_check_module(real_dir)
    covered = {p.name for g in mod.GLOBS for p in real_dir.glob(g)}
    # ⚠️ **2026-12-02（TODO-063 收尾）**：**不再有「遗留豁免」**
    #    ⇒ ⇒ ⇒ 覆盖外**一个都不许有** ⇒ ⇒ ⇒ ⇒ 比原来更严。
    uncovered = {
        p.name for p in real_dir.glob("*.py")
        if p.name not in covered and not p.name.startswith("__")
    }
    assert not uncovered, (
        f"这些迁移不在守门覆盖范围内（前缀白名单漏掉了新一波）: {sorted(uncovered)}"
    )


def test_check_detects_missing_if_not_exists(tmp_path):
    """故意写一个裸 op.create_index (无 if_not_exists), 应被检测出."""
    (tmp_path / "p7_s2_test_bad.py").write_text(
        '"""test bad migration"""\n'
        'from alembic import op\n'
        'revision = "p7_s2_test_bad"\n'
        'down_revision = "p7_s2_002"\n\n'
        'def upgrade():\n'
        '    op.create_index(\n'
        '        "ix_bad",\n'
        '        "tbl",\n'
        '        ["col"],\n'
        '    )\n',
        encoding="utf-8",
    )
    mod = _load_check_module(tmp_path)
    rc = mod.main()
    assert rc == 1, "应 FAIL (裸 op.create_index 无 if_not_exists)"
    # 验证 violation 列表捕获到错误
    violations = mod.check_migration(tmp_path / "p7_s2_test_bad.py")
    assert any("if_not_exists" in v for v in violations)


def test_check_detects_missing_if_exists_on_drop_table(tmp_path):
    """故意写一个裸 op.drop_table (无 if_exists), 应被检测出."""
    (tmp_path / "p7_s2_test_bad_drop.py").write_text(
        '"""test bad drop"""\n'
        'from alembic import op\n'
        'revision = "p7_s2_test_bad_drop"\n'
        'down_revision = "p7_s2_002"\n\n'
        'def downgrade():\n'
        '    op.drop_table("foo")\n',
        encoding="utf-8",
    )
    mod = _load_check_module(tmp_path)
    rc = mod.main()
    assert rc == 1
    violations = mod.check_migration(tmp_path / "p7_s2_test_bad_drop.py")
    assert any("if_exists" in v for v in violations)


def test_check_advisory_only_for_old_p7_s1_migrations(tmp_path):
    """老 p7_s1_* migration 不强制 (script 只检查 p7_s2_*); 用空目录模拟无新批."""
    mod = _load_check_module(tmp_path)  # 空目录, 无 p7_s2_*.py
    rc = mod.main()
    assert rc == 0, "无新批 migration 应直接通过 (advisory only)"


# ---------------------------------------------------------------------------
# bug-144: op.create_table 收到裸 sa.ForeignKey 位置参数 → alembic 静默丢弃
# ---------------------------------------------------------------------------


def test_check_detects_bare_foreign_key_positional_arg(tmp_path):
    """裸 sa.ForeignKey 位置参数必须被检出（bug-144 的真实形态）."""
    (tmp_path / "p7_s5_test_fk.py").write_text(
        '"""test bare foreign key"""\n'
        'from alembic import op\n'
        'import sqlalchemy as sa\n'
        'revision = "p7_s5_test_fk"\n'
        'down_revision = None\n\n'
        'def upgrade():\n'
        '    op.create_table(\n'
        '        "t",\n'
        '        sa.Column("id", sa.Integer(), primary_key=True),\n'
        '        sa.ForeignKey("users.user_id", name="fk_t_id_users"),\n'
        '    )\n',
        encoding="utf-8",
    )
    mod = _load_check_module(tmp_path)
    violations = mod.check_migration(tmp_path / "p7_s5_test_fk.py")
    assert any("ForeignKey" in v for v in violations), violations


def test_check_accepts_nested_foreign_key_inside_column(tmp_path):
    """正确写法（FK 嵌在 Column 里）不得误报."""
    (tmp_path / "p7_s5_test_ok.py").write_text(
        '"""test nested foreign key"""\n'
        'from alembic import op\n'
        'import sqlalchemy as sa\n'
        'revision = "p7_s5_test_ok"\n'
        'down_revision = None\n\n'
        'def upgrade():\n'
        '    op.create_table(\n'
        '        "t",\n'
        '        sa.Column("id", sa.Integer(), primary_key=True),\n'
        '        sa.Column(\n'
        '            "uid", sa.Integer(),\n'
        '            sa.ForeignKey("users.user_id", name="fk_t_uid_users"),\n'
        '            nullable=False,\n'
        '        ),\n'
        '        sa.UniqueConstraint("id", name="uq_t_id"),\n'
        '    )\n',
        encoding="utf-8",
    )
    mod = _load_check_module(tmp_path)
    assert mod.check_migration(tmp_path / "p7_s5_test_ok.py") == []


def test_check_accepts_constraint_objects_at_top_level(tmp_path):
    """Constraint 类对象在 create_table 顶层是**正确**写法, 不得误报.

    （初版这里写反了: 以为 `sa.PrimaryKeyConstraint` 也该被拦。它不是 ——
    Constraint 正是 create_table 接受的那一类，被拦的只有 `sa.ForeignKey`
    那种「被引用目标描述符」。）
    """
    (tmp_path / "p7_s5_test_constraints.py").write_text(
        '"""test constraint objects at top level"""\n'
        'from alembic import op\n'
        'import sqlalchemy as sa\n'
        'revision = "p7_s5_test_constraints"\n'
        'down_revision = None\n\n'
        'def upgrade():\n'
        '    op.create_table(\n'
        '        "t",\n'
        '        sa.Column("a", sa.Integer()),\n'
        '        sa.Column("b", sa.Integer()),\n'
        '        sa.PrimaryKeyConstraint("a", "b"),\n'
        '        sa.UniqueConstraint("a", name="uq_t_a"),\n'
        '        sa.CheckConstraint("a > 0", name="ck_t_a_pos"),\n'
        '        sa.ForeignKeyConstraint(["b"], ["t.a"], name="fk_t_b_a"),\n'
        '    )\n',
        encoding="utf-8",
    )
    mod = _load_check_module(tmp_path)
    assert mod.check_migration(tmp_path / "p7_s5_test_constraints.py") == []


def test_real_migrations_have_no_bare_positional_constraints():
    """真实迁移目录里现在没有裸位置参数（bug-144 已修）."""
    real_dir = SCRIPT_PATH.parent.parent / "alembic" / "versions"
    mod = _load_check_module(real_dir)
    for path in sorted(real_dir.glob("p7_*.py")):
        assert mod.check_migration(path) == [], path.name


# ---------------------------------------------------------------------------
# TODO-063 收尾（2026-12-02）：**batch 模式**的 create_index / drop_index
# ---------------------------------------------------------------------------
#
# ⚠️ **为什么 batch 模式要单独处理**：alembic 的 batch 代理
# （`with op.batch_alter_table(...) as batch_op:`）**静默吞掉**
# `if_not_exists` / `if_exists` ⇒ ⇒ ⇒ 加上 guard **看着加了、其实没加**
# ⇒ ⇒ ⇒ ⇒ 那正是本仓反复吃的亏（**守门绿着，语义没兜住**）
# ⇒ ⇒ ⇒ ⇒ 实测（2026-12-02）：预建同名索引 ⇒ batch 版带 guard **不报错**
# ⇒ ⇒ ⇒ ⇒ 而裸 `op.create_index` 同样场景会**跳过** ⇒ ⇒ ⇒ ⇒ 证明两者语义不同。
#
# ⇒ ⇒ ⇒ ⇒ 所以守门**不能要求** batch 调用带 guard（要求了就是逼人写假 guard）
# ⇒ ⇒ ⇒ ⇒ 但**也不能假装它幂等** ⇒ ⇒ ⇒ ⇒ 归入「该 op 无法幂等化」那一类。


def test_batch_mode_calls_are_not_required_to_carry_guards(tmp_path):
    """batch 代理的 create_index / drop_index **不要求** guard（加了也没用）。"""
    (tmp_path / "p7_s2_test_batch.py").write_text(
        '"""batch 模式"""\n'
        'from alembic import op\n'
        'revision = "p7_s2_test_batch"\n'
        'down_revision = "p7_s2_002"\n\n'
        'def upgrade():\n'
        '    with op.batch_alter_table("tbl") as batch_op:\n'
        '        batch_op.create_index(batch_op.f("ix_bad"), ["col"], unique=False)\n'
        '        batch_op.drop_index(batch_op.f("ix_old"))\n',
        encoding="utf-8",
    )
    mod = _load_check_module(tmp_path)
    violations = mod.check_migration(tmp_path / "p7_s2_test_batch.py")
    assert violations == [], f"batch 模式不该被判违规：{violations}"


def test_non_batch_calls_are_still_required_to_carry_guards(tmp_path):
    """⚠️ **对照**：裸 `op.create_index` 仍**必须**带 guard（别把判据放太宽）。"""
    (tmp_path / "p7_s2_test_plain.py").write_text(
        '"""裸 op"""\n'
        'from alembic import op\n'
        'revision = "p7_s2_test_plain"\n'
        'down_revision = "p7_s2_002"\n\n'
        'def upgrade():\n'
        '    op.create_index("ix_bad", "tbl", ["col"], unique=False)\n',
        encoding="utf-8",
    )
    mod = _load_check_module(tmp_path)
    violations = mod.check_migration(tmp_path / "p7_s2_test_plain.py")
    assert any("if_not_exists" in v for v in violations), violations


def test_batch_receiver_detection_is_by_ast_not_by_name(tmp_path):
    """⚠️ 判据 = **AST 里的 `with op.batch_alter_table(...) as X`** ⇒ 不是名字。

    ⇒ ⇒ ⇒ 名字可以随便起（`bm` / `b` / …）⇒ ⇒ ⇒ 靠名字判会漏。
    """
    (tmp_path / "p7_s2_test_batch_name.py").write_text(
        '"""名字不叫 batch_op 也一样"""\n'
        'from alembic import op\n'
        'revision = "p7_s2_test_batch_name"\n'
        'down_revision = "p7_s2_002"\n\n'
        'def upgrade():\n'
        '    with op.batch_alter_table("tbl") as bm:\n'
        '        bm.create_index(bm.f("ix_bad"), ["col"], unique=False)\n',
        encoding="utf-8",
    )
    mod = _load_check_module(tmp_path)
    violations = mod.check_migration(tmp_path / "p7_s2_test_batch_name.py")
    assert violations == [], f"batch 模式不该被判违规：{violations}"


# ---------------------------------------------------------------------------
# 覆盖度断言：**每个迁移文件都必须被某个 glob 命中**
# ---------------------------------------------------------------------------


def test_gate_fails_when_a_migration_is_not_covered(tmp_path, capsys):
    """⚠️⚠️ 「守门没跑，却看着是绿的」这一类坑的**结构性**堵法。

    ⇒ ⇒ ⇒ 加了一波新前缀却忘了加进 `GLOBS` ⇒ ⇒ ⇒ 那些迁移**静默**不在
    ⇒ ⇒ ⇒ ⇒ 检查范围 ⇒ ⇒ ⇒ ⇒ 而闸门照样报 OK ⇒ ⇒ ⇒ ⇒ 这里**直接失败**。
    """
    (tmp_path / "p99_new_wave.py").write_text(
        '"""新一波前缀"""\n'
        'from alembic import op\n'
        'revision = "p99_new_wave"\n'
        'down_revision = None\n\n'
        'def upgrade():\n'
        '    op.create_index("ix_ok", "tbl", ["col"], unique=False, if_not_exists=True)\n',
        encoding="utf-8",
    )
    mod = _load_check_module(tmp_path)
    rc = mod.main()
    assert rc == 1, "有迁移不在覆盖范围 ⇒ 守门必须 FAIL（不能看着是绿的）"
    err = capsys.readouterr().err
    assert "不在守门覆盖范围" in err, err
    assert "p99_new_wave" in err, err
