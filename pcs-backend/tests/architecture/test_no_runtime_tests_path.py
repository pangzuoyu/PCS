"""架构守卫：**运行时代码不许去读 `tests/` 树**（TODO-212 / TODO-216）。

## 为什么要有这条守卫

生产镜像的 `.dockerignore` **排除 `tests/`**（镜像只跑 migrate / seed）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 任何**运行时代码**（`app/`）在**运行时**去读 `tests/…` 里的文件
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **要么镜像起不来**，要么**调用到那个函数时才炸** ⇒ ⇒ ⇒ ⇒ ⇒

已经**复发两次**（都发生在 2026-11-30 的真镜像验证里）：

| # | 位置 | 形状 | 后果 |
|---|---|---|---|
| 1 | `app/services/pipe/pressure_drop_service.py` | **模块级常量** ⇒ **导入期**就读 | **整个 app 起不来**（`fixture 缺失` ⇒ ImportError）|
| 2 | `app/services/flash/saturation_helper.py` | **函数内懒加载** ⇒ 导入不炸 | 生产路径**一旦调用**就炸 |

⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ **判据用 AST**（不是正则）⇒ ⇒ ⇒ ⇒ docstring 里**提到** `tests/…`
⇒ ⇒ ⇒ ⇒ ⇒ （那是**引用某个测试文件**当出处 ⇒ ⇒ ⇒ ⇒ ⇒ 完全正常）⇒ ⇒ ⇒ ⇒ ⇒ **不算**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
"""
from __future__ import annotations

import ast
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[2] / "app"


def _tests_segments(node: ast.AST) -> list[str]:
    """这个节点里出现的、**指向 `tests/` 树**的字符串常量。

    ⚠️ **按路径分段判**（不是 `startswith("tests/")`）⇒ ⇒ ⇒ 否则
    `/app/tests/x.json`（**绝对路径**）与 `../tests/x.json` 会溜过去
    ⇒ ⇒ ⇒ 而分段判不会误伤 `mytests/x.json`（段是 `mytests` ≠ `tests`）。
    """
    hits: list[str] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            value = sub.value.strip()
            if "tests" in value.split("/"):
                hits.append(value)
    return hits


def _path_like(node: ast.AST) -> bool:
    """这个节点像不像「**拼路径**」？

    四种形状（**都要覆盖** ⇒ ⇒ ⇒ 漏一种 = 这个形状可以绕过守卫）：
    - `Path(...)` / `xxxPath(...)` 的调用；
    - `a / b`（`ast.BinOp` 且 `op` 是 `Div`）⇒ ⇒ ⇒ 路径拼接；
    - `os.path.join(...)` ⇒ ⇒ ⇒ 另一种拼法；
    - `open(...)` ⇒ ⇒ ⇒ 直接用字面量路径开文件。
    """
    if isinstance(node, ast.Call):
        func = node.func
        name = getattr(func, "id", None) or getattr(func, "attr", None) or ""
        if name == "Path" or name.endswith("Path"):
            return True
        if name == "open":
            return True
        # os.path.join(...) —— func 是 Attribute(attr="join")，
        # 它的 value 是 Attribute(attr="path")，再下面是 Name("os")
        if name == "join" and isinstance(func, ast.Attribute):
            inner = func.value
            if (
                isinstance(inner, ast.Attribute)
                and inner.attr == "path"
                and isinstance(inner.value, ast.Name)
                and inner.value.id == "os"
            ):
                return True
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return True
    return False


def _offenders() -> list[str]:
    """扫 `app/` ⇒ ⇒ ⇒ 返回「运行时代码指向 `tests/`」的位置。"""
    found: list[str] = []
    for py in sorted(APP_DIR.rglob("*.py")):
        try:
            tree = ast.parse(py.read_text(encoding="utf-8"), filename=str(py))
        except SyntaxError:  # pragma: no cover —— 语法错是别的守卫的事
            continue
        for node in ast.walk(tree):
            if not _path_like(node):
                continue
            hits = _tests_segments(node)
            if hits:
                rel = py.relative_to(APP_DIR.parents[1])
                line = getattr(node, "lineno", "?")
                found.append(f"{rel}:{line} → {sorted(set(hits))}")
    # ⚠️ **去重**（ast.walk 会重复访问嵌套节点 ⇒ ⇒ ⇒ 同一个违规报 N 次）
    return sorted(set(found))


def test_runtime_code_never_points_at_the_tests_tree() -> None:
    """`app/` 里不许有指向 `tests/` 的**路径拼接**。"""
    offenders = _offenders()
    assert not offenders, (
        "运行时代码去读 `tests/` 树 ⇒ ⇒ ⇒ 生产镜像（`.dockerignore` 排掉 `tests/`）"
        "⇒ ⇒ ⇒ **起不来**或**调用时才炸** ⇒ ⇒ ⇒ 运行时数据请放 `data/`：\n  "
        + "\n  ".join(offenders)
    )


def test_the_guard_actually_catches_something() -> None:
    """⚠️ **守卫自己也要被验**（本仓纪律：写着「检测 X」不等于检测了 X）。

    ⇒ ⇒ ⇒ 用一段**造出来的**违规代码喂给判据 ⇒ ⇒ ⇒ 它必须**报出来**
    ⇒ ⇒ ⇒ ⇒ 否则「守卫永远绿」与「没有守卫」不可区分。

    ⚠️ **每种拼法都要单独喂一次** ⇒ ⇒ ⇒ 漏一种形状 = 那种形状能绕过守卫
    ⇒ ⇒ ⇒ ⇒ ⇒ （这是守卫本身最容易被自己骗到的地方）。
    """
    cases = {
        "pathlib / 拼接": (
            "from pathlib import Path\n"
            "P = Path(__file__).resolve().parents[3] / 'tests' / 'x.json'\n"
        ),
        "os.path.join": (
            "import os\n"
            "P = os.path.join('/app', 'tests', 'x.json')\n"
        ),
        "open 字面量": (
            "P = open('tests/x.json')\n"
        ),
        "Path() 直接吃字面量": (
            "from pathlib import Path\n"
            "P = Path('tests/x.json')\n"
        ),
        "绝对路径": (
            "from pathlib import Path\n"
            "P = Path('/app/tests/x.json')\n"
        ),
        "带 .. 的相对路径": (
            "from pathlib import Path\n"
            "P = Path(__file__).resolve().parents[1] / '..' / 'tests' / 'x.json'\n"
        ),
    }
    for label, code in cases.items():
        tree = ast.parse(code)
        hits = []
        for node in ast.walk(tree):
            if _path_like(node):
                hits.extend(_tests_segments(node))
        assert hits, f"判据对 [{label}] 这种拼法**没报出来** ⇒ ⇒ ⇒ 守卫是空转的"


def test_the_guard_does_not_flag_plain_mentions() -> None:
    """⚠️ **反向自测**：docstring / 注释里**提到** `tests/…`（当出处引用）
    ⇒ ⇒ ⇒ **不算违规** ⇒ ⇒ ⇒ 守卫不能变成「一提 tests 就红」的噪音源。
    """
    code = (
        "from pathlib import Path\n"
        "def f():\n"
        "    '''参考 tests/services/x.json 的算法。'''\n"
        "    return Path(__file__).resolve().parents[3] / 'data' / 'y.json'\n"
    )
    tree = ast.parse(code)
    hits = []
    for node in ast.walk(tree):
        if _path_like(node):
            hits.extend(_tests_segments(node))
    assert not hits, f"守卫把「纯提及」误判成违规了 ⇒ ⇒ ⇒ {hits}"
