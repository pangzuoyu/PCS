"""`scripts/check_todo_ledger.py` 的守卫（TODO-217）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在**仓库根**（不在后端包里）⇒ ⇒ ⇒ 而本仓**只有后端这一套 pytest**
⇒ ⇒ ⇒ ⇒ 仓库根的脚本没有别的落点 ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（`tests/scripts/` 已经是「仓内脚本的守卫」的落点 · 先例：
`test_check_route_doc_coverage.py`）。

## 本文件钉的规则

1. ⚠️ **守卫自己也要被验**（本仓纪律：写着「检测 X」不等于检测了 X）
   ⇒ ⇒ ⇒ 合成几份**造出来的**台账 ⇒ ⇒ ⇒ 每一处漂移都必须**被报出来**
   ⇒ ⇒ ⇒ ⇒ 否则「守卫永远绿」与「没有守卫」不可区分。
2. ⚠️ **解析不了就响亮失败**（`ParseProblem`）⇒ ⇒ ⇒ 不是「当作没有」。
3. ⚠️ **只断数量是不够的**（2026-12-01 实测：open 表 74 行 / 正文真开着 74 条
   ⇒ ⇒ ⇒ **数量恰好相等** ⇒ ⇒ ⇒ 却有 **3 条错位**）⇒ ⇒ ⇒ 必须断**集合**。
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "check_todo_ledger.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_todo_ledger", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load_module()


def _todos(
    open_rows: list[tuple[str, str]],
    closed_rows: list[tuple[str, str, str]],
    bodies: list[str],
    declared_open: int | None = None,
    declared_closed: int | None = None,
) -> str:
    """合成一份 `TODOS.md`。

    ⚠️ `declared_*` 给 `None` ⇒ ⇒ ⇒ **按实际算**（省得每个用例都写数字）。
    """
    n_open = len(open_rows)
    n_closed = len({n for n, _t, _d in closed_rows if n.startswith("TODO-")})
    d_open = n_open if declared_open is None else declared_open
    d_closed = n_closed if declared_closed is None else declared_closed
    lines = [
        "# TODOS",
        "",
        "最后全量核销：2026-10-06。",
        "",
        f"> **2026-11-23 瘦身**：⇒ ⇒ **已关闭**的 {d_closed} 条整体搬进归档。",
        "",
        "## 📋 还开着的条目（**一眼看完**）",
        "",
        f"⚠️ **正文里只有还开着的条目**（{d_open} 条）⇒ ⇒ **已关闭**的 {d_closed} 条。",
        "",
        "| 编号 | 严重度 | 条目 |",
        "|---|---|---|",
    ]
    for num, title in open_rows:
        lines.append(f"| `{num}` |  | {title} |")
    # ⚠️ **正文必须在「已关闭」段之前** ⇒ ⇒ ⇒ 真文件就是这个布局
    # ⇒ ⇒ ⇒ 脚本的 `strip_generated_blocks` 遇到「## ✅ 已关闭」就**截断**
    # ⇒ ⇒ ⇒ ⇒ 正文若放在它后面 ⇒ ⇒ ⇒ 会被**整个截掉**（2026-12-01 踩过）
    lines += bodies
    lines += [
        "",
        "---",
        "",
        "## ✅ 已关闭（**正文已搬进归档**）",
        "",
        "⚠️ **为什么搬走**：⇒ ⇒ 原文逐字保留在归档里。",
        "",
        "| 编号 | 条目 | 关闭日期 |",
        "|---|---|---|",
    ]
    for num, title, date in closed_rows:
        lines.append(f"| `{num}` | {title} | {date} |")
    lines.append("")
    return "\n".join(lines)


def _archive(bodies: list[str] | None = None, with_index: bool = False) -> str:
    out = [
        "# TODOS 归档 —— **已关闭**的条目（正文逐字保留）",
        "",
        "> 归档说明。",
        "",
    ]
    if with_index:
        out += [
            "## 索引",
            "",
            "| 编号 | 条目 | 关闭日期 |",
            "|---|---|---|",
            "| `TODO-001` | 某条 | 2026-01-01 |",
            "",
        ]
    out += ["---", ""]
    out += bodies or []
    return "\n".join(out)


def _codes(problems: list[str]) -> set[str]:
    return {p.split(" ", 1)[0] for p in problems}


# ---------------------------------------------------------------------------
# 1 · 合成台账的**正常态** ⇒ ⇒ ⇒ 零问题
# ---------------------------------------------------------------------------


def test_a_synthetic_consistent_ledger_has_no_problems() -> None:
    """⚠️ **基线**：造一份自洽的台账 ⇒ ⇒ ⇒ 闸门必须**零问题**。

    ⇒ ⇒ ⇒ 否则「闸门永远红」与「闸门有效」不可区分。
    """
    text = _todos(
        open_rows=[("TODO-001", "还开着的一条")],
        closed_rows=[("TODO-002", "已关的一条", "2026-01-01")],
        bodies=["## TODO-001: 还开着的一条", "", "正文。", ""],
    )
    arch = _archive(["## TODO-002: 已关的一条", "", "正文。"])
    led = mod.parse_ledger(text, arch)
    assert mod.check(led) == []


# ---------------------------------------------------------------------------
# 2 · 每一处漂移都必须**被报出来**（守卫自己也要被验）
# ---------------------------------------------------------------------------


def test_c1_open_count_mismatch_is_reported() -> None:
    text = _todos(
        open_rows=[("TODO-001", "a"), ("TODO-002", "b")],
        closed_rows=[("TODO-003", "c", "2026-01-01")],
        bodies=["## TODO-001: a", ""],
        declared_open=1,  # 声明说 1，表里 2 行
    )
    arch = _archive(["## TODO-003: c"])
    problems = mod.check(mod.parse_ledger(text, arch))
    assert "C1" in _codes(problems), problems


def test_c2_closed_count_mismatch_is_reported() -> None:
    text = _todos(
        open_rows=[],
        closed_rows=[("TODO-001", "a", "2026-01-01")],
        bodies=[],
        declared_closed=99,
    )
    arch = _archive([])
    problems = mod.check(mod.parse_ledger(text, arch))
    assert "C2" in _codes(problems), problems


def test_c3_closed_entry_left_in_open_table_is_reported() -> None:
    """⚠️ 已闭却还在 open 表 ⇒ ⇒ ⇒ **C3** 要报。"""
    text = _todos(
        open_rows=[("TODO-001", "a"), ("TODO-002", "b")],
        closed_rows=[("TODO-002", "b", "2026-01-01")],
        bodies=["## TODO-001: a", ""],
    )
    arch = _archive(["## TODO-002: b"])
    problems = mod.check(mod.parse_ledger(text, arch))
    assert "C3" in _codes(problems), problems


def test_c4_duplicate_number_in_closed_table_is_reported() -> None:
    text = _todos(
        open_rows=[],
        closed_rows=[
            ("TODO-001", "a", "2026-01-01"),
            ("TODO-001", "批次汇总行", "2026-01-01"),
        ],
        bodies=[],
    )
    problems = mod.check(mod.parse_ledger(text, _archive([])))
    assert "C4" in _codes(problems), problems


def test_c5_open_entry_missing_from_index_is_reported() -> None:
    """⚠️ 正文里还开着却没进 open 表 ⇒ ⇒ ⇒ **C5** 要报。"""
    text = _todos(
        open_rows=[("TODO-001", "a")],
        closed_rows=[("TODO-002", "b", "2026-01-01")],
        bodies=["## TODO-001: a", "", "## TODO-009: 漏列的一条", ""],
    )
    problems = mod.check(mod.parse_ledger(text, _archive(["## TODO-002: b"])))
    assert "C5" in _codes(problems), problems


def test_c5_does_not_fire_for_a_range_row() -> None:
    """⚠️ `TODO-121~127` 这种**范围行**不是编号 ⇒ ⇒ ⇒ 不得当成条目。"""
    text = _todos(
        open_rows=[("TODO-001", "a")],
        closed_rows=[
            ("TODO-121", "x", "2026-01-01"),
            ("TODO-121~127", "批次汇总", "2026-01-01"),
        ],
        bodies=["## TODO-001: a", ""],
    )
    problems = mod.check(mod.parse_ledger(text, _archive([])))
    assert "C4" not in _codes(problems), problems
    assert "C5" not in _codes(problems), problems


def test_c6_ghost_row_in_open_table_is_reported() -> None:
    """⚠️ open 表里有、**正文里没有**的行 ⇒ ⇒ ⇒ **C6** 要报。"""
    text = _todos(
        open_rows=[("TODO-001", "a"), ("TODO-404", "幽灵")],
        closed_rows=[],
        bodies=["## TODO-001: a", ""],
    )
    problems = mod.check(mod.parse_ledger(text, _archive([])))
    assert "C6" in _codes(problems), problems


def test_c7_second_index_table_in_archive_is_reported() -> None:
    """⚠️ 归档里还有第二张索引表 ⇒ ⇒ ⇒ **C7** 要报（两份真相源）。"""
    text = _todos(
        open_rows=[("TODO-001", "a")],
        closed_rows=[("TODO-002", "b", "2026-01-01")],
        bodies=["## TODO-001: a", ""],
    )
    arch = _archive(["## TODO-002: b"], with_index=True)
    problems = mod.check(mod.parse_ledger(text, arch))
    assert "C7" in _codes(problems), problems


def test_c8_archive_entry_missing_from_closed_table_is_reported() -> None:
    text = _todos(
        open_rows=[("TODO-001", "a")],
        closed_rows=[],
        bodies=["## TODO-001: a", ""],
    )
    arch = _archive(["## TODO-404: 归档里有、索引里没有"])
    problems = mod.check(mod.parse_ledger(text, arch))
    assert "C8" in _codes(problems), problems


def test_c8_recognises_the_legacy_done_heading() -> None:
    """⚠️ 归档里老格式 `## ✅ DONE —— TODO-xxx` 也要被认出来。"""
    text = _todos(
        open_rows=[("TODO-001", "a")],
        closed_rows=[],
        bodies=["## TODO-001: a", ""],
    )
    arch = _archive(["## ✅ DONE —— TODO-404: 老格式"])
    problems = mod.check(mod.parse_ledger(text, arch))
    assert "C8" in _codes(problems), problems


# ---------------------------------------------------------------------------
# 3 · 数量相等但**内容错位** ⇒ ⇒ ⇒ 仍要报（2026-12-01 实测的假绿）
# ---------------------------------------------------------------------------


def test_equal_counts_but_wrong_members_is_still_reported() -> None:
    """⚠️ **只断数量 = 假绿**：open 表 2 行 / 正文真开着 2 条
    ⇒ ⇒ ⇒ 数量相等 ⇒ ⇒ ⇒ 却**一个都不是同一批** ⇒ ⇒ ⇒ 必须报。
    """
    text = _todos(
        open_rows=[("TODO-001", "a"), ("TODO-002", "b")],
        closed_rows=[("TODO-002", "b", "2026-01-01")],
        bodies=["## TODO-001: a", "", "## TODO-003: c", ""],
    )
    arch = _archive(["## TODO-002: b"])
    problems = mod.check(mod.parse_ledger(text, arch))
    assert problems, "数量相等但内容错位 ⇒ ⇒ ⇒ 闸门必须报出来"
    assert {"C3", "C5", "C6"} & _codes(problems), problems


# ---------------------------------------------------------------------------
# 4 · 解析不了 ⇒ ⇒ ⇒ 响亮失败
# ---------------------------------------------------------------------------


def test_missing_open_section_raises() -> None:
    with pytest.raises(mod.ParseProblem):
        mod.parse_ledger("# TODOS\n\n没有 open 段\n", _archive([]))


def test_missing_closed_table_raises() -> None:
    text = _todos(open_rows=[], closed_rows=[], bodies=[])
    broken = text.replace("| 编号 | 条目 | 关闭日期 |", "| 编号 | 条目 |")
    with pytest.raises(mod.ParseProblem):
        mod.parse_ledger(broken, _archive([]))


def test_missing_count_declaration_raises() -> None:
    text = _todos(open_rows=[], closed_rows=[], bodies=[])
    broken = text.replace("还开着的条目**（0 条）", "还开着 0 条")
    with pytest.raises(mod.ParseProblem):
        mod.parse_ledger(broken, _archive([]))


# ---------------------------------------------------------------------------
# 5 · **真台账**必须自洽（防止脚本本身与仓库现状脱节）
# ---------------------------------------------------------------------------


def test_the_real_ledger_is_consistent() -> None:
    """⚠️ **仓库里真的那份**台账必须过闸 ⇒ ⇒ ⇒ 否则闸门只是摆设。"""
    src = (REPO_ROOT / "TODOS.md").read_text(encoding="utf-8")
    arch = (REPO_ROOT / "docs" / "archives" / "TODOS-closed.md").read_text(encoding="utf-8")
    problems = mod.check(mod.parse_ledger(src, arch))
    assert not problems, "真台账不自洽：\n" + "\n".join(problems)


# ---------------------------------------------------------------------------
# 6 · `scripts/slim_todos.py` 的改动：**在副本上**跑 ⇒ ⇒ ⇒ 证明它不丢数据
# ---------------------------------------------------------------------------


def _load_slim():
    spec = importlib.util.spec_from_file_location("slim_todos", SCRIPT.parent / "slim_todos.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_slim_todos_write_on_a_copy_keeps_everything(tmp_path, monkeypatch) -> None:
    """⚠️ `slim_todos.py --write` 在**副本**上跑 ⇒ ⇒ ⇒ 三件事必须成立：

    ① **已关闭的行一条不丢**（它要「剥掉旧索引块 ⇒ ⇒ ⇒ 重生成」
       ⇒ ⇒ ⇒ 剥错了就是**丢条目** ⇒ ⇒ ⇒ 本批的第一版迁移脚本就是这么丢的）；
    ② **幂等**（跑两次 ⇒ ⇒ ⇒ 结果**逐字相同** ⇒ ⇒ ⇒ 可复跑）；
    ③ 归档里**不再**有第二张索引表（唯一真相源）。

    ⇒ ⇒ ⇒ 用**副本** ⇒ ⇒ ⇒ 真台账绝不被这个脚本碰到（它仍会误归档 ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 那是 TODO-218 的事）。
    """
    slim = _load_slim()
    src = tmp_path / "TODOS.md"
    arch = tmp_path / "TODOS-closed.md"
    src.write_text(
        _todos(
            open_rows=[("TODO-001", "还开着")],
            closed_rows=[("TODO-002", "已关", "2026-01-01")],
            bodies=["## TODO-001: 还开着", "", "正文。", ""],
        ),
        encoding="utf-8",
    )
    arch.write_text(_archive(["## TODO-002: 已关"]), encoding="utf-8")

    monkeypatch.setattr(slim, "SRC", src)
    monkeypatch.setattr(slim, "ARCHIVE", arch)
    monkeypatch.setattr(sys, "argv", ["slim_todos.py", "--write"])
    slim.main()
    first = (src.read_text(encoding="utf-8"), arch.read_text(encoding="utf-8"))

    # ① 已关闭的行还在
    assert "| `TODO-002` |" in first[0], first[0][:400]
    # ③ 归档里没有第二张索引表
    assert "## 索引" not in first[1], first[1][:400]

    # ② 幂等：再跑一次 ⇒ ⇒ ⇒ 逐字相同
    slim.main()
    second = (src.read_text(encoding="utf-8"), arch.read_text(encoding="utf-8"))
    assert second == first, "跑两次结果不同 ⇒ ⇒ ⇒ 不是幂等"


def test_slim_todos_does_not_archive_a_merely_checkmarked_entry(tmp_path, monkeypatch) -> None:
    """⚠️ **TODO-218 的回归守卫**：正文里**有 ✅** ⇒ ⇒ ⇒ **不等于**已关闭。

    ⇒ ⇒ ⇒ 旧判据（「正文里只有一个 ✅ 小节 ⇒ 整条已闭合」）⇒ ⇒ ⇒ 会把它搬进归档
    ⇒ ⇒ ⇒ 而它**不在** closed 表里 ⇒ ⇒ ⇒ ⇒ **台账说它开着、脚本说它闭了**
    ⇒ ⇒ ⇒ ⇒ 同一件事两个真相 ⇒ ⇒ ⇒ ⇒ 本条钉住「**只有 closed 表说了算**」。
    """
    slim = _load_slim()
    src = tmp_path / "TODOS.md"
    arch = tmp_path / "TODOS-closed.md"
    src.write_text(
        _todos(
            open_rows=[("TODO-001", "还开着")],
            closed_rows=[],  # ★ closed 表里**没有**它
            bodies=[
                "## TODO-001: 还开着",
                "",
                "✅ **已落地**（某次裁决）",
                "",
                "正文。",
                "",
            ],
        ),
        encoding="utf-8",
    )
    arch.write_text(_archive([]), encoding="utf-8")

    monkeypatch.setattr(slim, "SRC", src)
    monkeypatch.setattr(slim, "ARCHIVE", arch)
    monkeypatch.setattr(sys, "argv", ["slim_todos.py", "--write"])
    slim.main()
    assert "## TODO-001" in src.read_text(encoding="utf-8"), (
        "正文里有 ✅ 就被搬进归档了 ⇒ ⇒ ⇒ 旧判据还在生效 ⇒ ⇒ ⇒ 台账与脚本两个真相"
    )
    assert "TODO-001" not in arch.read_text(encoding="utf-8")


def test_slim_todos_archives_an_entry_that_is_in_the_closed_table(tmp_path, monkeypatch) -> None:
    """⚠️ **反过来**：closed 表里**有**它 ⇒ ⇒ ⇒ 它的正文**该**被搬进归档。"""
    slim = _load_slim()
    src = tmp_path / "TODOS.md"
    arch = tmp_path / "TODOS-closed.md"
    src.write_text(
        _todos(
            open_rows=[("TODO-001", "还开着")],
            closed_rows=[("TODO-002", "已关", "2026-01-01")],
            bodies=["## TODO-001: 还开着", "", "正文。", "", "## TODO-002: 已关", "", "正文。", ""],
        ),
        encoding="utf-8",
    )
    arch.write_text(_archive([]), encoding="utf-8")

    monkeypatch.setattr(slim, "SRC", src)
    monkeypatch.setattr(slim, "ARCHIVE", arch)
    monkeypatch.setattr(sys, "argv", ["slim_todos.py", "--write"])
    slim.main()
    assert "## TODO-002" not in src.read_text(encoding="utf-8"), "closed 表里有它 ⇒ ⇒ ⇒ 该搬"
    assert "## TODO-002" in arch.read_text(encoding="utf-8"), "正文该搬进归档"


# ---------------------------------------------------------------------------
# 9 · C9：正文已写闭合、却还在 open 表里 ⇒ ⇒ ⇒ 索引漏登记（台账漂移）
# ---------------------------------------------------------------------------


def test_c9_body_already_closed_but_still_open_is_reported() -> None:
    """⚠️ **C1~C8 断不了的盲区**：正文里写着「已闭合」，索引表却没登记。

    ⇒ ⇒ ⇒ 这正是本批人工核出来的 4 条（TODO-158 / 161 / 197b / 131）
    ⇒ ⇒ ⇒ 台账闸必须自己抓住它 ⇒ ⇒ ⇒ 不能只靠人记得登记。
    """
    text = _todos(
        open_rows=[("TODO-001", "其实已闭合的一条")],
        closed_rows=[],
        bodies=[
            "## TODO-001: 其实已闭合的一条",
            "",
            "**现状**（2026-11-17）：真根因已定位 ⇒ ⇒ **2026-11-17 关闭 · `cebf48d`**。",
            "",
        ],
    )
    led = mod.parse_ledger(text, _archive())
    problems = mod.check(led)
    assert "C9" in _codes(problems), problems
    assert any("TODO-001" in p for p in problems), problems


def test_c9_recognises_the_human_ruling_subsection_shape() -> None:
    """人裁后落地的形状：`### ✅ 2026-11-24 · **已裁 + 已落地**` ⇒ ⇒ ⇒ 也算闭合。"""
    text = _todos(
        open_rows=[("TODO-002", "人裁后已落地")],
        closed_rows=[],
        bodies=[
            "## TODO-002: 人裁后已落地",
            "",
            "### ✅ 2026-11-24 · **已裁 + 已落地**（P10-J · T2）",
            "",
            "⇒ ⇒ 落地：迁移 `p10_005` + 端点。",
            "",
        ],
    )
    led = mod.parse_ledger(text, _archive())
    assert "C9" in _codes(mod.check(led))


def test_c9_does_not_fire_for_a_plain_mention_of_a_sibling() -> None:
    """⚠️ **不得**把正文里随便一句「已落地」当闭合 ⇒ ⇒ ⇒ 假阳性会淹没闸门。

    ⇒ ⇒ ⇒ 判据只用「**带日期 + 动作**」的两种形状。
    """
    text = _todos(
        open_rows=[("TODO-003", "还开着")],
        closed_rows=[],
        bodies=[
            "## TODO-003: 还开着",
            "",
            "兄弟条目 TODO-100 已落地 ⇒ ⇒ ⇒ 但**本条**只闭了子项 ⇒ ⇒ ⇒ 仍开着。",
            "",
        ],
    )
    led = mod.parse_ledger(text, _archive())
    assert "C9" not in _codes(mod.check(led))


def test_c9_does_not_read_the_closed_table_as_the_last_item_body() -> None:
    """⚠️ **最后一条**的正文不得包含文末那张 closed 表 ⇒ ⇒ ⇒ 否则 C9 误报。

    （closed 表的行里写着「（2026-11-03 关闭 · `b127495`）」⇒ ⇒ ⇒ 若把它算进
    最后一条的正文 ⇒ ⇒ ⇒ C9 会对**最后一条**误报。）
    """
    text = _todos(
        open_rows=[("TODO-004", "最后一条还开着")],
        closed_rows=[("TODO-005", "已关的一条", "2026-11-03 关闭 · `b127495`")],
        bodies=["## TODO-004: 最后一条还开着", "", "正文。", ""],
    )
    led = mod.parse_ledger(text, _archive())
    assert "C9" not in _codes(mod.check(led)), mod.check(led)


def test_c9_respects_the_keep_open_escape_hatch() -> None:
    """`KEEP_OPEN` 里的条目（只闭了子项）⇒ ⇒ ⇒ 不许被 C9 咬。"""
    text = _todos(
        open_rows=[("TODO-192", "只闭了子项")],
        closed_rows=[],
        bodies=[
            "## TODO-192: 只闭了子项",
            "",
            "**已落地**（零迁移）⇒ ⇒ ⇒ 但整条仍有另一半 ⇒ ⇒ ⇒ 仍开着。",
            "",
        ],
    )
    led = mod.parse_ledger(text, _archive())
    assert "C9" not in _codes(mod.check(led)), mod.check(led)


def test_c9_recognises_the_ruling_pointer_shape() -> None:
    """**条目前置的裁决结论**也算闭合标记（2026-12-02 补的形状③）。

    ⚠️ **为什么补这条**：TODO-177 的正文**第一行**就写着
    `↪️ **已关闭**（2026-11-25 · **P10-J-T1 落地**）`（下面三段明确标注
    是历史记录）⇒ ⇒ ⇒ 但此前两种形状都**匹配不上它**
    ⇒ ⇒ ⇒ 它在 open 表里躺了 7 天，闸门一直绿 ⇒ ⇒ ⇒ 登记漏了没人知道。
    """
    text = _todos(
        open_rows=[("TODO-177", "正文已写已关闭")],
        closed_rows=[],
        bodies=[
            "## TODO-177: 正文已写已关闭",
            "",
            "↪️ **已关闭**（2026-11-25 · **P10-J-T1 落地**）—— 现在可执行了：",
            "",
            "**现状**（历史记录）：……",
            "",
        ],
    )
    led = mod.parse_ledger(text, _archive())
    assert "C9" in _codes(mod.check(led)), mod.check(led)


def test_c9_does_not_fire_for_a_pointer_mentioning_a_sibling() -> None:
    """⚠️ **不得**把「提到别人的关闭结论」当闭合 ⇒ ⇒ ⇒ 假阳性会淹没闸门。

    ⇒ 形状③ 必须**行首锚定**（`^↪️`）⇒ ⇒ ⇒ 「① **TODO-137 的迁移已关闭**」
    这种**行内**提及**不**匹配（实测：TODO-145 就是这个形状 ⇒ 它仍开着）。
    """
    text = _todos(
        open_rows=[("TODO-145", "提到了兄弟条目的关闭")],
        closed_rows=[],
        bodies=[
            "## TODO-145: 提到了兄弟条目的关闭",
            "",
            "① **TODO-137 的迁移已关闭**（2026-11-24）⇒ ⇒ ⇒ 但**本条**仍开着。",
            "",
        ],
    )
    led = mod.parse_ledger(text, _archive())
    assert "C9" not in _codes(mod.check(led)), mod.check(led)


# ---------------------------------------------------------------------------
# `scripts/slim_todos.py` 的**计数口径**必须与闸门一致（2026-12-02 实测踩到）
# ---------------------------------------------------------------------------


def test_slim_todos_counts_bug_ids_like_the_gate() -> None:
    r"""⚠️ **脚本写的头部数字 == 闸门数的口径** ⇒ ⇒ ⇒ 否则「脚本一跑就把闸门跑红」。

    **实测（2026-12-02）**：`slim_todos.py` 的计数口径只数 `TODO-*`
    ⇒ ⇒ ⇒ closed 表里有 `bug-*` 行时（当时有 `bug-190`）
    ⇒ ⇒ ⇒ 头部写 **156** · 闸门数 **157** ⇒ ⇒ ⇒ ⇒ **闸门红**
    ⇒ ⇒ ⇒ ⇒ 根因 = 两边口径不同（闸门 `ID_RE` 含 `bug-\d+[a-z]?`）。

    ⇒ ⇒ ⇒ 本例**实跑**脚本的干跑输出 ⇒ ⇒ ⇒ 拿它写的「累计 N 条」
    ⇒ ⇒ ⇒ 与闸门从**当前** `TODOS.md` 数出来的 unique 编号数比对。
    """
    import subprocess

    slim = REPO_ROOT / "scripts" / "slim_todos.py"
    out = subprocess.run(
        [sys.executable, str(slim)], capture_output=True, text=True, check=False
    )
    assert out.returncode == 0, out.stderr
    assert "累计" in out.stdout, out.stdout

    # ⚠️ 脚本写的那个数
    m = re.search(r"累计 (\d+) 条", out.stdout)
    assert m, out.stdout
    script_n = int(m.group(1))

    # ⚠️ 闸门口径数出来的那个数（**同一份** `TODOS.md`）
    text = (REPO_ROOT / "TODOS.md").read_text(encoding="utf-8")
    tail = text[text.index("## ✅ 已关闭") :]
    ids = {
        raw
        for raw in re.findall(r"^\|\s*`([^`]+)`\s*\|", tail, re.M)
        if mod.ID_RE.match(raw)
    }

    assert script_n == len(ids), (
        f"slim_todos 写「累计 {script_n} 条」· 闸门数 {len(ids)} 条 ⇒ 口径不一致"
    )
