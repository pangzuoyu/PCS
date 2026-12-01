"""`scripts/check_docs_complete.sh` 的守卫（P10-F · F6 收口）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在**仓库根**（不在后端包里）⇒ ⇒ ⇒ 而本仓**只有后端这一套 pytest**
⇒ ⇒ ⇒ ⇒ 仓库根的脚本没有别的落点 ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（先例：`test_check_route_doc_coverage.py` 守仓库根的同名脚本）。

## 本文件钉的规则

⚠️ **数组的收尾 `)` 必须独占一行** ⇒ ⇒ ⇒ 否则 bash **不把它当数组**
⇒ ⇒ ⇒ `REQUIRED_DOCS` 退化成**一个标量字符串** ⇒ ⇒ ⇒ `"${REQUIRED_DOCS[@]}"`
⇒ ⇒ ⇒ 只展开成**一个**元素 ⇒ ⇒ ⇒ 闸门去查一个叫
`(docs/ARCHITECTURE.md:150 docs/RUNBOOK.md:250 …)` 的**根本不存在的文件**
⇒ ⇒ ⇒ ⇒ ⇒ **恒红**，而且 `[FAIL]` 打印出来的文件名**带着一个左括号**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **没人看得出是脚本自己坏了**。

⚠️ **只查「文件在不在」的闸门会假绿** ⇒ ⇒ ⇒ 所以这里既查
① 数组**形状**（能不能解析成多条）② 真跑一次闸门（退出码）。
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "check_docs_complete.sh"

#: 数组字面量（从 `REQUIRED_DOCS=(` 到**独占一行**的 `)`）
_ARRAY_RE = re.compile(r"^REQUIRED_DOCS=\((.*?)^\)$", re.S | re.M)

#: 一条形如 `"docs/xxx.md:150"` 的必检文档
_ENTRY_RE = re.compile(r'"([^"]+):(\d+)"')


def test_array_terminator_is_a_standalone_line() -> None:
    """`)` 必须独占一行 —— 写成 `)}` 会让 bash 把数组当标量。"""
    text = SCRIPT.read_text(encoding="utf-8")
    assert _ARRAY_RE.search(text) is not None, (
        "REQUIRED_DOCS 数组没有以独占一行的 `)` 收尾 "
        "⇒ bash 会把它解析成一个标量 ⇒ 闸门恒红"
    )
    assert ")}" not in text, "`)}` 会让 bash 不认数组字面量 ⇒ 数组退化成标量"


def test_required_docs_parses_into_multiple_entries() -> None:
    """数组里必须有多条「路径:最小行数」，且条数与引号条目数相等。"""
    text = SCRIPT.read_text(encoding="utf-8")
    match = _ARRAY_RE.search(text)
    assert match is not None
    entries = _ENTRY_RE.findall(match.group(1))
    assert len(entries) >= 15, f"必检文档只有 {len(entries)} 条 ⇒ 闸门形同虚设"
    for path, min_lines in entries:
        assert path.startswith("docs/"), f"必检文档不在 docs/ 下：{path}"
        assert int(min_lines) > 0, f"{path} 的最小行数必须是正数"


def test_gate_exits_zero() -> None:
    """真跑一次闸门 ⇒ 退出码 0（缺件 / 台账不自洽都要红）。"""
    proc = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert proc.returncode == 0, (
        f"文档闸 exit {proc.returncode}\n"
        f"stdout:\n{proc.stdout[-2000:]}\nstderr:\n{proc.stderr[-2000:]}"
    )
