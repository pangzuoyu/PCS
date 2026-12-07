"""ws 接收的**架构棘轮**：`receive_json()` 只许出现在有界 helper 里（TODO-251）。

## 为什么需要

`WebSocketTestSession.receive_json()` **没有超时** ⇒ ⇒ ⇒ 消息没送达
（Redis 抖动 / pub/sub 丢包）⇒ ⇒ ⇒ **永久挂起**。

⇒ ⇒ ⇒ 实测（2026-12-07 · 批 H）：PG 车道**连挂两次**（41 线程全在
`futex_do_wait` · CPU 0 · 无 DB 阻塞会话）⇒ ⇒ ⇒ 批末闸门「跑不完」
⇒ ⇒ ⇒ 「车道绿不绿」**不可判定** ⇒ ⇒ ⇒ ⇒ 而**间歇性** ⇒ ⇒ ⇒ 一次绿
**证明不了**它不会挂。

⇒ ⇒ ⇒ 修法不是「记得加超时」⇒ ⇒ ⇒ 是**让裸调用不可能**：

- 唯一允许的 `receive_json()` 调用点 = 有界 helper
  （`tests/api/v1/test_ws_notifications.py::_receive_json_with_timeout`）
  ⇒ ⇒ ⇒ 它带墙钟上限 ⇒ ⇒ ⇒ 超时即 **fail**（不是 skip ⇒ 不是假绿）；
- 任何**其他**地方的 `receive_json()` ⇒ ⇒ ⇒ **红**。

⚠️ 扫的是**调用**（`ast.Call`）⇒ ⇒ ⇒ 讲解用的 docstring 提及不误伤。
"""

from __future__ import annotations

import ast
from pathlib import Path

TESTS_ROOT = Path(__file__).resolve().parents[1]

#: 唯一允许出现 `receive_json()` 的函数名。
ALLOWED_ENCLOSING_FUNCTION = "_receive_json_with_timeout"


def _python_files() -> list[Path]:
    return sorted(TESTS_ROOT.rglob("*.py"))


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(TESTS_ROOT.parent))
    except ValueError:
        # 变异自证用的 tmp 文件（在仓外）⇒ 直接用绝对路径
        return str(path)


def scan_offenders(path: Path) -> list[str]:
    """返回该文件里「不在允许函数内的 `receive_json()` 调用」。"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    offenders: list[str] = []

    class _Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.stack: list[str] = []

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self.stack.append(node.name)
            self.generic_visit(node)
            self.stack.pop()

        visit_AsyncFunctionDef = visit_FunctionDef  # type: ignore[assignment]

        def visit_Call(self, node: ast.Call) -> None:
            func = node.func
            is_receive = isinstance(func, ast.Attribute) and func.attr == "receive_json"
            if is_receive and ALLOWED_ENCLOSING_FUNCTION not in self.stack:
                offenders.append(
                    f"{_rel(path)}:{node.lineno}: receive_json() 不在 "
                    f"{ALLOWED_ENCLOSING_FUNCTION}() 内 ⇒ ⇒ ⇒ 无超时 ⇒ ⇒ ⇒ 会挂死"
                )
            self.generic_visit(node)

    _Visitor().visit(tree)
    return offenders


def test_no_unbounded_ws_receive_anywhere() -> None:
    offenders: list[str] = []
    for path in _python_files():
        offenders.extend(scan_offenders(path))
    assert not offenders, "发现无界的 ws 接收（TODO-251）：\n" + "\n".join(offenders)


def test_the_guard_allows_the_sanctioned_helper() -> None:
    """正向对照：helper 内部的调用**不该**被报出来。"""
    path = (
        TESTS_ROOT / "api" / "v1" / "test_ws_notifications.py"
    )
    assert path.exists(), f"helper 所在文件不见了：{path}"
    assert not scan_offenders(path), scan_offenders(path)


def test_the_guard_detects_a_bare_receive(tmp_path: Path) -> None:
    """变异自证：把 helper 换回裸调用 ⇒ ⇒ ⇒ 棘轮必须红。"""
    bad = tmp_path / "test_bad_ws.py"
    bad.write_text(
        "def test_x(ws):\n"
        "    assert ws.receive_json()['id'] == 1\n",
        encoding="utf-8",
    )
    assert scan_offenders(bad), "裸 receive_json() 竟然没被检出 ⇒ ⇒ ⇒ 棘轮失效"


def test_the_guard_does_not_flag_docstring_mentions(tmp_path: Path) -> None:
    """讲解用的字符串提及**不许**误伤。"""
    doc_only = tmp_path / "test_doc.py"
    doc_only.write_text(
        '"""这里讲解 ws.receive_json() 没有超时。"""\n\n\ndef test_x():\n    assert True\n',
        encoding="utf-8",
    )
    assert not scan_offenders(doc_only)
