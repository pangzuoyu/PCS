"""行锁的**架构棘轮**：只有共用核心能写 `with_for_update()`（TODO-119）。

## 为什么需要

仓里**站着的铁律**（`.wolf/cerebrum.md:478` · C-1 / bug-2122）：

> **凡是用 `with_for_update()` 的 select，都必须加
> `.execution_options(populate_existing=True)`**
> —— 加锁读的**目的**就是读「锁住的那一行」⇒ 那行**永远赢**。

⚠️ 这条铁律**过去全靠人记住** ⇒ ⇒ ⇒ 实测 4 处加锁读里**有 2 处漏了**
（`deliverable_service.sign_step` · `numbering_service.next_value`/`reset`）
⇒ ⇒ ⇒ **没有任何东西会红** ⇒ ⇒ ⇒ ⇒ 漏了的那两处**今天无害**
（没人预读过那两行）⇒ ⇒ ⇒ ⇒ **但离 C-1 只差一次预读**
⇒ ⇒ ⇒ ⇒ ⇒ 而 C-1 的后果是「行锁形同虚设 ⇒ 并发两次都成功」。

⇒ ⇒ ⇒ 修法不是「再提醒一次」⇒ ⇒ ⇒ 是**让手写变得不可能**：

- `app/db/locking.py::apply_row_lock` = **唯一**能写 `with_for_update()` 的地方
  ⇒ ⇒ ⇒ 两个子句**绑死** ⇒ ⇒ ⇒ 漏不掉；
- 本棘轮 ⇒ **任何人**在 `app/` 里手写一条 `with_for_update()`
  ⇒ ⇒ ⇒ **立刻红**。

## 规则（**倒过来**的）

不是「认出已知的几种写法」⇒ ⇒ ⇒ 而是「**除唯一出口外，一律禁止**」
⇒ ⇒ ⇒ 默认拒绝、显式放行（`ALLOWED_FILES`）。

⚠️ 规则 1 抓的是**任何** `ast.Attribute(attr="with_for_update")`
—— **即使没被调用**（`.with_for_update` 当属性引用也算）
⇒ ⇒ ⇒ 否则「先取方法引用、后面再调」能绕过。

⚠️ 规则 2 抓**裸 SQL 字符串**里的 `FOR UPDATE`
⇒ ⇒ ⇒ 因为 `text("SELECT ... FOR UPDATE")` 能绕过规则 1
⇒ ⇒ ⇒ 且它**同样**要 `populate_existing`（SQLAlchemy 的 `text()` **没有**
`with_for_update()` 可用 ⇒ ⇒ ⇒ 只能靠 `execution_options`）。

⚠️ **不扫全部字符串常量** ⇒ ⇒ ⇒ 仓里现有 **24 处** docstring 提到
`SELECT ... FOR UPDATE`（**讲解**用的）⇒ ⇒ ⇒ 全扫 = 误伤满仓
⇒ ⇒ ⇒ ⇒ 只扫 **`text()` / `exec_driver_sql()` 的实参**。

## ⚠️ 守卫必须**被看见红过**

一个从来没红过的守卫，等于没有守卫 ⇒ 本文件带**负控**：
造几个**违例**文件喂给扫描器，断言它**确实**报出来
⇒ ⇒ ⇒ 扫描器自己的灵敏度是**被测出来的**，不是被假设的。
"""
from __future__ import annotations

import ast
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2] / "app"

#: 允许出现 `with_for_update()` 的文件（**唯一出口**）。
#: ⚠️ 加行必须写理由 —— 这是**显式放行**，不是顺手一提。
ALLOWED_FILES: frozenset[str] = frozenset({"db/locking.py"})

#: 裸 SQL 的构造方式（`text(...)` / `exec_driver_sql(...)`）—— 规则 2 的入口。
RAW_SQL_CALLS: frozenset[str] = frozenset({"text", "exec_driver_sql"})

#: 裸 SQL 里出现它 = 手写行锁（规则 2）。
RAW_LOCK_MARKER = "FOR UPDATE"


def _python_files() -> list[Path]:
    return sorted(p for p in APP_ROOT.rglob("*.py"))


def _rel(path: Path) -> str:
    return str(path.relative_to(APP_ROOT))


def _for_update_attributes(tree: ast.AST) -> list[ast.Attribute]:
    """所有 `with_for_update` **属性**（含未调用的）。

    ⚠️ 用 `ast.walk` + `isinstance(node, ast.Attribute)` ⇒ ⇒ ⇒
    `.with_for_update()` 与 `.with_for_update` **都**被抓到。
    """
    return [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Attribute) and n.attr == "with_for_update"
    ]


def _raw_sql_lock_strings(tree: ast.AST) -> list[tuple[int, str]]:
    """`text(...)` / `exec_driver_sql(...)` 实参里含 `FOR UPDATE` 的。

    ⚠️ **只**看这两个调用的**字符串常量**实参 ⇒ ⇒ ⇒ docstring 里提到
    `SELECT ... FOR UPDATE` **不**算（那是讲解，不是裸 SQL）。
    """
    hits: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
        if name not in RAW_SQL_CALLS:
            continue
        for arg in node.args:
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                if RAW_LOCK_MARKER in arg.value.upper():
                    hits.append((node.lineno, arg.value))
    return hits


def scan_offenders(path: Path) -> list[str]:
    """扫**一个**文件，返回它违反的规则（空列表 = 干净）。

    ⚠️ 纯函数（只读、不依赖仓库状态）⇒ **负控**可以直接喂它造出来的文件。
    """
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    offenders: list[str] = []

    for attr in _for_update_attributes(tree):
        offenders.append(f"手写 `with_for_update`（行 {attr.lineno}）")

    for lineno, raw in _raw_sql_lock_strings(tree):
        offenders.append(f"裸 SQL 里手写行锁（行 {lineno}）：{raw!r}")

    return offenders


def test_no_module_outside_the_locking_core_writes_for_update() -> None:
    """除**唯一出口**外，`app/` 里不许出现 `with_for_update()` 或裸 `FOR UPDATE`。"""
    offenders: list[str] = []
    for path in _python_files():
        rel = _rel(path)
        if rel in ALLOWED_FILES:
            continue
        for offender in scan_offenders(path):
            offenders.append(f"{rel}: {offender}")

    assert not offenders, (
        f"加行锁只允许在 {sorted(ALLOWED_FILES)}（唯一出口）：{offenders}"
    )


def test_the_guard_allows_the_sanctioned_core() -> None:
    """**唯一出口**本身必须存在（守卫不能指向一个不存在的文件）。"""
    for rel in ALLOWED_FILES:
        assert (APP_ROOT / rel).exists(), f"唯一出口 {rel} 不存在"


def test_the_guard_detects_a_hand_rolled_with_for_update(tmp_path: Path) -> None:
    """⚠️ **负控** —— 手写 `.with_for_update()` 必须被抓到。"""
    offender = tmp_path / "offender.py"
    offender.write_text(
        "from sqlalchemy import select\n"
        "\n"
        "\n"
        "def build():\n"
        "    return select(X).where(X.id == 1).with_for_update()\n",
        encoding="utf-8",
    )

    assert scan_offenders(offender), "扫描器没抓到手写 `with_for_update` ⇒ 守卫是空壳"


def test_the_guard_detects_an_uncalled_with_for_update(tmp_path: Path) -> None:
    """⚠️ **负控** —— **未调用**的属性引用也必须被抓到。

    否则「先取方法引用、后面再调」能绕过规则 1。
    """
    offender = tmp_path / "offender2.py"
    offender.write_text(
        "def build(stmt):\n"
        "    lock = stmt.with_for_update\n"
        "    return lock\n",
        encoding="utf-8",
    )

    assert scan_offenders(offender), "扫描器没抓到未调用的 `with_for_update` ⇒ 守卫是空壳"


def test_the_guard_detects_raw_sql_for_update(tmp_path: Path) -> None:
    """⚠️ **负控** —— 裸 SQL 里的 `FOR UPDATE` 必须被抓到。

    `text("SELECT ... FOR UPDATE")` 能绕过规则 1 ⇒ ⇒ ⇒ 规则 2 存在的原因。
    """
    offender = tmp_path / "offender3.py"
    offender.write_text(
        "from sqlalchemy import text\n"
        "\n"
        "\n"
        "def q():\n"
        '    return text("SELECT * FROM t WHERE id = 1 FOR UPDATE")\n',
        encoding="utf-8",
    )

    assert scan_offenders(offender), "扫描器没抓到裸 SQL 的 `FOR UPDATE` ⇒ 守卫是空壳"


def test_the_guard_does_not_flag_docstring_mentions(tmp_path: Path) -> None:
    """⚠️ **别误伤** —— docstring 里**讲解** `SELECT ... FOR UPDATE` 不算违规。

    ⇒ 仓里现有 24 处这样的提及 ⇒ ⇒ ⇒ 全扫 = 误伤满仓。
    """
    innocent = tmp_path / "innocent.py"
    innocent.write_text(
        '"""这个模块用 `SELECT ... FOR UPDATE` 加行锁。"""\n'
        "\n"
        "\n"
        "def f():\n"
        '    return "FOR UPDATE 出现在字符串里也不算"\n',
        encoding="utf-8",
    )

    assert scan_offenders(innocent) == []


def test_the_guard_does_not_flag_populate_existing_alone(tmp_path: Path) -> None:
    """⚠️ **别误伤** —— 只写 `execution_options(populate_existing=True)` 不是违规。

    （它本身是**好**的；违规的是**手写** `with_for_update`。）
    """
    innocent = tmp_path / "innocent2.py"
    innocent.write_text(
        "def f(stmt):\n"
        "    return stmt.execution_options(populate_existing=True)\n",
        encoding="utf-8",
    )

    assert scan_offenders(innocent) == []
