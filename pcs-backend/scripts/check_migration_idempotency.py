"""检查 alembic migrations 是否用 if_exists / if_not_exists (F-P3-002 fix).

防 R0 回退: 新 migration 写裸 op.create_table / op.create_index /
op.drop_constraint 会让 alembic upgrade → downgrade → upgrade 循环失败
(局部应用恢复场景需手动 alembic downgrade -1).

本脚本检查规则（见 SAFE_OPS，空列表 = 该 op 无法幂等化，不检查）:
- op.create_index: 应有 if_not_exists=True
- op.drop_index / op.drop_table: 应有 if_exists=True

⚠️ **约束类 op 无法幂等化，故不检查**。alembic 1.19.1 的
`Operations.create_unique_constraint` / `create_check_constraint` 签名里**没有**
`if_not_exists` 形参（只有 `**kw`），而 PG 也不支持 `ADD CONSTRAINT IF NOT
EXISTS`。实测把 `if_not_exists=True` 传进去不报错，但会被 `**kw` 静默吞掉、
最终不产生任何 if-not-exists 语义 —— 属于「看起来加了 guard 其实没加」，
比不加更危险。故约束幂等只能靠 downgrade 侧 `drop_constraint(if_exists=True)`
兜底。

退出码:
- 0: 全部通过 (含 advisory)
- 1: 有 critical violation (新 migration 未带 idempotency)
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "alembic" / "versions"
SAFE_OPS = {
    # create_table 不支持 if_not_exists (alembic API), 由 drop_table if_exists 兜底
    "op.create_table": [],
    "op.create_index": ["if_not_exists"],
    "op.drop_table": ["if_exists"],
    "op.drop_index": ["if_exists"],
    "op.add_column": [],  # PG 不支持 ADD COLUMN IF NOT EXISTS in < 9.6; skip
    # 约束类: alembic/PG 均无 if_not_exists, 见模块 docstring —— 不可检查
    "op.create_unique_constraint": [],
    "op.create_check_constraint": [],
}


# op.create_table(*args) 转发给 DDL 编译器, 编译器按对象类型分派; 不是 Column 或
# Constraint 的会被**静默丢弃 —— 不报错不告警**。bug-144: 4 条外键全部这样丢了,
# 而 user_projects 是 BLOCKER-3 IDOR 守卫读的表。
#
# ⚠️ **`sa.ForeignKey` 刻意不在允许列表里** —— 它是「被引用目标描述符」, 不是
# Constraint, 属于必须嵌进 Column 里的东西。允许列表只收真正的表元素:
# Column 与四种 *Constraint。
_CREATE_TABLE_ALLOWED_ARGS = frozenset({
    "Column",
    "PrimaryKeyConstraint",
    "UniqueConstraint",
    "ForeignKeyConstraint",
    "CheckConstraint",
})
# 第一个位置参数是表名字符串, 不查
_CREATE_TABLE_SKIP_ARGS = 1

# 已知历史缺陷的迁移: 缺陷本身**已被后续迁移修掉**, 但原迁移已应用, 不能改写
# （改了会让已部署库的 alembic_version 与文件内容对不上）。
# 故显式豁免并标注 bug 号 —— 新写的迁移落到这个形态时闸门必须拦。
# 加新条目前先确认: 该缺陷确已被某条 down_revision 在后的迁移修复。
KNOWN_HISTORICAL_DEFECTS = {
    # bug-144: 4 条外键被静默丢弃。已由 p7_s5_007_user_projects_fks 补回,
    #          该迁移 down_revision = p7_s5_006, 在本文件之后。
    "p7_open_010_user_projects_blocker3.py",
}


#: `op.batch_alter_table(...) as X:` 里的 `X` ⇒ ⇒ ⇒ `X.create_index(...)`
#: 走的是 alembic 的 **batch 代理** ⇒ ⇒ ⇒ 而 batch 代理
#: **静默吞掉** `if_not_exists` / `if_exists`（实测 2026-12-02）：
#:
#: ```python
#: op.create_index("ix_t_c", "t", ["c"])          # 先建好
#: with op.batch_alter_table("t") as batch_op:
#:     batch_op.create_index(batch_op.f("ix_t_c"), ["c"], if_not_exists=True)
#: ⇒ 不报错 ⇒ ⇒ ⇒ guard **没生效**（裸 op 同样场景会跳过 ⇒ 证明区别）
#: ```
#:
#: ⇒ ⇒ ⇒ ⇒ 所以**要求** batch 调用带 guard ＝ **要求一个「看着加了、其实没加」
#: 的假 guard** ⇒ ⇒ ⇒ ⇒ 那正是本仓反复吃的亏（**守门绿着，语义没兜住**）
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ batch 模式**无法幂等化** ⇒ ⇒ ⇒ ⇒ 与
#: `op.create_table`（同一类：API 不支持）**同等对待**：不检查、也不假装检查。
#:
#: ⚠️ **判据 = `with op.batch_alter_table(...) as X` 的 AST**，不是「名字叫
#: `batch_op`」⇒ ⇒ ⇒ 名字可以随便起 ⇒ ⇒ ⇒ 靠名字判会漏。
_BATCH_ALTER_TABLE = "batch_alter_table"


def _batch_receivers(tree: ast.AST) -> set[str]:
    """`with op.batch_alter_table(...) as X:` 里的那些 `X`（batch 代理名）。"""
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.With, ast.AsyncWith)):
            continue
        for item in node.items:
            if item.optional_vars is None:
                continue
            call = item.context_expr
            if not isinstance(call, ast.Call):
                continue
            func = call.func
            if (
                isinstance(func, ast.Attribute)
                and func.attr == _BATCH_ALTER_TABLE
                and isinstance(func.value, ast.Name)
            ):
                target = item.optional_vars
                if isinstance(target, ast.Name):
                    names.add(target.id)
    return names


def _check_create_table_args(node: ast.Call, filename: str) -> list[str]:
    """op.create_table 的位置参数必须是 Column / Constraint, 否则会被静默丢弃."""
    violations = []
    for arg in node.args[_CREATE_TABLE_SKIP_ARGS:]:
        if not isinstance(arg, ast.Call):
            continue
        func = arg.func
        if not isinstance(func, ast.Attribute):
            continue
        if func.attr not in _CREATE_TABLE_ALLOWED_ARGS:
            hint = "（应嵌进 sa.Column 内）" if func.attr == "ForeignKey" else ""
            violations.append(
                f"{filename}:{arg.lineno}: op.create_table 位置参数 "
                f"sa.{func.attr}(...) 不是 Column/Constraint, 会被 alembic 静默丢弃{hint}"
            )
    return violations


def check_migration(path: Path) -> list[str]:
    """Return list of violations for missing idempotency guards.

    ⚠️ **必须用 AST 判定，不能用「行内子串 + 上下 8 行窗口」**。旧实现栽在
    `p7_s3_005_gas_media_and_low_temp_heat.py`：该文件 `downgrade()` 的 docstring
    写着「删两张子表 (if_exists 幂等)」，而下面两行 `op.drop_table` 实际**没带**
    `if_exists` —— docstring 里的 `if_exists` 落进了上下文窗口，闸门判为已加 guard，
    长期报 0 violations。这与此前「84 条」漂移低估是同一类根因：拿字符串猜结构。

    同时检查 `op.create_table` 的位置参数类型（bug-144）。这是**纯 AST** 判定,
    不比对 metadata, 因此不受 `TODOS.md` 记录的「循环式迁移导致列覆盖比对
    257 假阳性」那个问题影响。
    """
    violations = []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError as exc:  # 语法错误不该被当成「通过」
        return [f"{path.name}: 语法错误 {exc}"]

    check_args = path.name not in KNOWN_HISTORICAL_DEFECTS
    #: batch 代理名 ⇒ ⇒ ⇒ 它的 create_index / drop_index **无法幂等化**
    #: （guard 会被**静默吞掉** ⇒ ⇒ ⇒ 加了也是假 guard ⇒ ⇒ ⇒ 不检查）
    batch_receivers = _batch_receivers(tree)

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute) or not isinstance(func.value, ast.Name):
            continue
        if func.value.id in batch_receivers:
            # ⚠️ batch 代理 ⇒ guard 无效 ⇒ ⇒ ⇒ 不要求（要求了就是假 guard）
            continue
        op_name = f"op.{func.attr}"
        if op_name == "op.create_table" and check_args:
            violations.extend(_check_create_table_args(node, path.name))
        guards = SAFE_OPS.get(op_name)
        if not guards:
            continue
        present = {kw.arg for kw in node.keywords}
        missing = [g for g in guards if g not in present]
        if missing:
            violations.append(
                f"{path.name}:{node.lineno}: {op_name} 缺 idempotency guard "
                f"(期望 {missing})"
            )
    return violations


#: 守门覆盖的迁移前缀。历史演进（覆盖范围随修完随推进）：
#:   ① 4 个前缀的白名单 → ② 2026-10-07 收敛为 `p7_*`（那 9 个既有文件
#:      已补齐 guard，白名单随之取消）→ ③ **2026-10-20 补上 `p9_*`**。
#:
#: ⚠️ ③ 的起因：实测 `p9_001`~`p9_007` 这 7 个文件**从未被检查过**，
#:    其中 `p9_002` / `p9_003` / `p9_005` 共 17 处违规，而守门每次都报 OK
#:    —— 这正是本仓反复吃的亏：**守门没跑，却看着是绿的**。
#:
#: ⚠️ **前缀白名单天生会漏掉「新一串前缀」** ⇒ ① 加新一波迁移时**必须**把
#:    它的前缀加进这里（`tests/scripts/test_check_migration_idempotency.py::
#:    test_covered_globs_include_every_migration_prefix` 会红），② 或把它写进
#:    历史上靠「前缀白名单」排除旧迁移 ⇒ ⇒ ⇒ **2026-12-02 起不再有白名单**
#:    （`GLOBS` 列全 + `main()` 里有**覆盖度断言** ⇒ 漏了就 FAIL）。
#:
#: ⚠️ **2026-11-12（P10-A）**：`p10_*` 本来落在 `LEGACY_PREFIXES` 的 `"p1"`
#:    前缀里（`"p10_001".startswith("p1")` ⇒ True）⇒ **棘轮抓不到它**
#:    ⇒ 新迁移会被**静默排除在守门之外**（守门报 OK，实则没检查）。
#:    ⇒ 显式把 `p10_*.py` 加进 GLOBS。（这正是「守门没跑，却看着是绿的」
#:    那一类：**白名单的字符串前缀会吃掉更新的前缀**。）
GLOBS = (
    "p1_*.py", "p1sprint1_*.py", "p2_*.py", "p3_*.py", "p3sim_*.py",
    "p4_*.py", "p5_*.py", "p6_*.py", "p7_*.py", "p8_*.py",
    "p9_*.py", "p10_*.py", "2026_*.py",
    "dd47298c9c38_*.py", "15421f7d5afb_*.py",
)

#: ⚠️ **2026-12-02（TODO-063 收尾）**：**覆盖外的前缀已经清零** ⇒ ⇒ ⇒
#:    `GLOBS` 现在列的是**全部**迁移前缀（146 个文件，0 violations）⇒ ⇒ ⇒
#:    守门**不再有盲区** ⇒ ⇒ ⇒ ⇒ 并且 `main()` 里有**覆盖度断言**
#:    （每个 `alembic/versions/*.py` 都必须被某个 glob 命中 ⇒ 否则**直接 FAIL**）
#:    ⇒ ⇒ ⇒ ⇒ 那是「**守门没跑，却看着是绿的**」这一类坑的**结构性**堵法。
#: ⚠️⚠️ **不要写裸 `"p1"` / `"p2"` / `"p3"`**（2026-11-12 评审 M-3）：
#: `startswith("p1")` 会把 **`p11_…` / `p12_…` / `p10_…`** 一并吃掉
#: ⇒ 将来加一波新前缀而忘了加进 `GLOBS` ⇒ 棘轮**不会红**
#: ⇒ 新迁移被**静默排除在守门之外**（守门报 OK，实则没检查）。
#: ⇒ 这里把历史前缀写成**带下划线/具体形态**的精确形式
#: （`p1_` `p1s` `p2_` `p3_` `p3s` …）⇒ `p11_x` 不再被吞。


def main() -> int:
    violations: list[str] = []
    paths = sorted({p for g in GLOBS for p in MIGRATIONS_DIR.glob(g)})
    # ⚠️⚠️ **覆盖度断言**（TODO-063 收尾 · 2026-12-02）
    #    —— 「守门没跑，却看着是绿的」这一类坑的**结构性**堵法：
    #    每加一波新前缀而忘了加进 `GLOBS` ⇒ ⇒ ⇒ 那些迁移**静默**不在检查范围
    #    ⇒ ⇒ ⇒ ⇒ 而闸门照样报 OK ⇒ ⇒ ⇒ ⇒ 这里**直接失败** ⇒ ⇒ ⇒ ⇒ 不给机会。
    all_files = {
        p for p in MIGRATIONS_DIR.glob("*.py") if not p.name.startswith("__")
    }
    uncovered = sorted(p.name for p in all_files - set(paths))
    if uncovered:
        print(
            f"FAIL: {len(uncovered)} 个迁移文件**不在守门覆盖范围**内：{uncovered}"
            " ⇒ ⇒ ⇒ 把它们的前缀加进 `GLOBS`（不要加裸前缀 ⇒ 会吃掉更新的前缀）",
            file=sys.stderr,
        )
        return 1
    for path in paths:
        violations.extend(check_migration(path))

    if not violations:
        print(f"OK: 0 violations in {len(paths)} migrations ({' '.join(GLOBS)})")
        return 0

    print(f"FAIL: {len(violations)} violations:")
    for v in violations:
        print(f"  {v}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
