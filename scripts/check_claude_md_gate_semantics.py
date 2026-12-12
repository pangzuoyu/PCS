#!/usr/bin/env python3
"""`CLAUDE.md` 闸门清单里每条脚本的**语义**必须与脚本源码一致（bug-2363）。

## 它和 `check_claude_md_gate_paths.py` 的分工

| 守卫 | 管什么 | 管不了什么 |
|---|---|---|
| `check_claude_md_gate_paths.py` | **路径存在** | 「写法对不对」 |
| **本脚本** | **判据形态**（退出码能不能信）· **运行环境**（用哪个解释器 / 在哪跑） | 路径存在 |

## 为什么要有它

⚠️ **真实发生过的形状**（2026-12-12 · 批 A4 ⇒ bug-2363）：
`CLAUDE.md` 的闸门清单里写「⚠️ **退出码恒 0** ⇒ **别拿退出码判它成功**」
⇒ ⇒ ⇒ 而 `check_openapi_payload_coverage.py` 的**源码里就有 `return 1`**
⇒ ⇒ ⇒ 那条标注**教人忽略一个真的判据** ⇒ ⇒ ⇒ ⇒ **真回归会被放过**。

⇒ ⇒ ⇒ 病根与 TODO-285 同源：**清单里关于脚本的说法是手写的** ⇒ ⇒ ⇒ 会漂
⇒ ⇒ ⇒ ⇒ 漂了没人发现（照抄的人只会照着错话做）。

⇒ ⇒ ⇒ ⇒ 处置：**别再手写** ⇒ ⇒ ⇒ **从脚本自己的源码派生** ⇒ ⇒ ⇒ 再核对文档。

## 派生两条事实（**只看源码**）

| 事实 | 怎么派生 | 含义 |
|---|---|---|
| `has_nonzero_exit` | Python：`return <非零>` / `sys.exit(<非零>)` / `SystemExit(<非零>)`；Shell：`set -e` 或 `exit <非零>` | **退出码是不是判据** |
| `needs_backend_venv` | Python：import 了 `app` 包（或后端目录下的第三方库）；Shell：调了 `python`/`pytest` 却**没有**自给自足（`uv run` / 自己 `cd`） | **必须用后端 venv 的解释器吗** |

## 三条规则

- **R1a**：脚本**有**非零退出路径 ⇒ ⇒ ⇒ 文档**不许**说「退出码不可信」
  ⇒ ⇒ ⇒ （说了 = 教人忽略判据 = 假绿）；
- **R1b**：脚本**没有**非零退出路径 ⇒ ⇒ ⇒ 文档**必须**说「退出码不可信」
  ⇒ ⇒ ⇒ （不说 = 「exit 0 = 通过」= 假绿）；
- **R2**：脚本**需要后端 venv** ⇒ ⇒ ⇒ 调用它的上下文**必须**给出后端 venv 的跑法
  ⇒ ⇒ ⇒ （没给 = `ModuleNotFoundError` = 闸门根本没启动 = 假绿）。

## 用法

    python3 scripts/check_claude_md_gate_semantics.py          # 退出码 0 = 过
    python3 scripts/check_claude_md_gate_semantics.py --list   # 只列派生出来的事实
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path

#: 仓库根（`scripts/` 的上一级）
REPO_ROOT = Path(__file__).resolve().parents[1]

#: 复用「路径存在性」守卫的抽取 / 解析 ⇒ ⇒ ⇒ **不另写一份**（免得两份真相源）
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_claude_md_gate_paths as _paths  # noqa: E402

#: 「这条脚本的退出码不可信」类措辞 ⇒ ⇒ ⇒ 出现它 ⇒ ⇒ ⇒ 文档在教人忽略退出码
_DISCLAIMER_RE = re.compile(
    r"退出码恒\s*0|退出码不可信|别拿退出码|退出码不代表|退出码不看|退出码不能(?:当判据|信)"
)

#: 「用后端 venv 的解释器跑」的几种写法
_VENV_RE = re.compile(
    r"cd\s+(\./)?pcs-backend\b|--project\s+pcs-backend\b|pcs-backend/\.venv/bin/python"
)

#: 一行是不是**真的在调用**某个脚本 ⇒ ⇒ ⇒ 只在调用处才谈得上「怎么跑 / 怎么判」
_INVOCATION_RE = re.compile(r"(?:^|[\s;&|(\[{「（【=，、：])(?:bash|python3?|uv|node)\s")

#: 文档在**拿退出码当判据**的说法（`RC 0` / `exit 0` / 「退出码」）
_EXIT_CODE_CLAIM_RE = re.compile(r"RC\s*0|exit\s*0|退出码")

#: Shell：非零退出的两条来源（`set -e` ⇒ 失败即退；显式 `exit <非零>`）
_SH_SET_E_RE = re.compile(r"^\s*set\s+-[a-z]*e", re.MULTILINE)
_SH_EXIT_RE = re.compile(r"\bexit\s+[1-9]")
#: Shell：调了 python/pytest ⇒ ⇒ ⇒ 需要某个解释器
_SH_PY_RE = re.compile(r"(?:^|[\s;&|(])(?:python3?|pytest)\s")
#: Shell：**自给自足** ⇒ ⇒ ⇒ 自己能搞定解释器 ⇒ ⇒ ⇒ 不要求调用方准备
_SH_SELF_RE = re.compile(r"uv\s+run|cd\s+\"?\$\(dirname")


@dataclass(frozen=True)
class ScriptFacts:
    """从**脚本源码**派生出来的两条事实。"""

    path: Path
    has_nonzero_exit: bool
    needs_backend_venv: bool


@dataclass(frozen=True)
class DocRef:
    """文档里的一处脚本引用 + 它所在的上下文。"""

    token: str
    line: int
    context: str
    is_invocation: bool


def _py_facts(path: Path) -> ScriptFacts:
    """从 Python 源码派生事实。"""
    source = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(source)
    except SyntaxError:  # pragma: no cover —— 守卫不该因语法错炸掉
        return ScriptFacts(path, has_nonzero_exit=False, needs_backend_venv=False)

    has_nonzero_exit = False
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Return):
            value = node.value
            if isinstance(value, ast.Constant) and isinstance(value.value, int) and value.value != 0:
                has_nonzero_exit = True
        if isinstance(node, ast.Call):
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            if name in {"exit", "SystemExit"}:
                for arg in node.args:
                    if (
                        isinstance(arg, ast.Constant)
                        and isinstance(arg.value, int)
                        and arg.value != 0
                    ):
                        has_nonzero_exit = True
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imports.add(node.module.split(".")[0])

    stdlib = set(sys.stdlib_module_names)
    third_party = {name for name in imports if name not in stdlib and name != "__future__"}
    in_backend = "pcs-backend" in path.parts
    needs_backend_venv = "app" in imports or (in_backend and bool(third_party))
    return ScriptFacts(path, has_nonzero_exit, needs_backend_venv)


def _sh_facts(path: Path) -> ScriptFacts:
    """从 Shell 源码派生事实。"""
    source = path.read_text(encoding="utf-8")
    has_nonzero_exit = bool(_SH_SET_E_RE.search(source) or _SH_EXIT_RE.search(source))
    invokes_python = bool(_SH_PY_RE.search(source))
    self_provisioned = bool(_SH_SELF_RE.search(source))
    needs_backend_venv = invokes_python and not self_provisioned
    return ScriptFacts(path, has_nonzero_exit, needs_backend_venv)


def derive_facts(path: Path) -> ScriptFacts:
    """派生一个脚本的事实（按扩展名分派）。"""
    if path.suffix == ".py":
        return _py_facts(path)
    if path.suffix == ".sh":
        return _sh_facts(path)
    return ScriptFacts(path, has_nonzero_exit=False, needs_backend_venv=False)


def _is_gate_script(path: Path) -> bool:
    """是不是「闸门脚本」⇒ ⇒ ⇒ 在 `scripts/` 目录下（且不在 `tests/` 里）。"""
    return "scripts" in path.parts and "tests" not in path.parts


def _normalize(text: str) -> str:
    """去掉 markdown 强调 / 代码标记 ⇒ ⇒ ⇒ 否则 `**退出码恒 0**` 这种写法**匹配不到**。

    ⚠️ 手写措辞的判据**必须**先归一化 ⇒ ⇒ ⇒ 否则粗体一个词就把守卫**骗过去**了。
    """
    return re.sub(r"[*`]", "", text)


def _fenced_blocks(lines: list[str]) -> list[tuple[int, int]]:
    """所有围栏代码块的（起, 止）行号区间（0 基 · 闭区间）。"""
    blocks: list[tuple[int, int]] = []
    start: int | None = None
    for index, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            if start is None:
                start = index
            else:
                blocks.append((start, index))
                start = None
    return blocks


def extract_refs(text: str) -> list[DocRef]:
    """抽出所有脚本引用 + 各自的上下文（行文本 + 所在围栏代码块）。"""
    lines = text.splitlines()
    blocks = _fenced_blocks(lines)
    refs: list[DocRef] = []
    for ref in _paths.extract_refs(text):
        index = ref.line - 1
        context = lines[index] if index < len(lines) else ""
        for start, end in blocks:
            if start <= index <= end:
                context = "\n".join(lines[start : end + 1])
                break
        context = _normalize(context)
        refs.append(
            DocRef(
                token=ref.token,
                line=ref.line,
                context=context,
                is_invocation=bool(_INVOCATION_RE.search(context)),
            )
        )
    return refs


def check_text(text: str, repo_root: Path) -> list[str]:
    """检查一份文档正文 ⇒ 返回问题清单（空 = 过）。"""
    problems: list[str] = []
    refs = extract_refs(text)
    checked: list[tuple[DocRef, ScriptFacts]] = []
    for ref in refs:
        resolved = _paths.resolve(ref.token, repo_root)
        if resolved is None or not _is_gate_script(resolved):
            continue
        checked.append((ref, derive_facts(resolved)))

    if not checked:
        problems.append("文档里**一条闸门脚本都没解析到** ⇒ ⇒ ⇒ 闸门空跑 ⇒ ⇒ ⇒ 判失败")
        return problems

    for ref, facts in checked:
        name = facts.path.name
        disclaimer = bool(_DISCLAIMER_RE.search(ref.context))
        if facts.has_nonzero_exit and disclaimer:
            problems.append(
                f"第 {ref.line} 行说 `{name}` 的**退出码不可信** ⇒ ⇒ ⇒ "
                f"但它源码里**有非零退出路径** ⇒ ⇒ ⇒ 退出码**是**判据 "
                f"⇒ ⇒ ⇒ 这条标注会让人忽略真回归"
            )
        if not facts.has_nonzero_exit and not disclaimer:
            claims_exit_code = bool(_EXIT_CODE_CLAIM_RE.search(ref.context))
            if claims_exit_code or ref.is_invocation:
                problems.append(
                    f"第 {ref.line} 行的 `{name}` **没有任何非零退出路径** ⇒ ⇒ ⇒ "
                    f"「exit 0 = 通过」是**假绿** ⇒ ⇒ ⇒ 文档必须标注「退出码不可信 ⇒ 逐条读输出」"
                )
        if (
            facts.needs_backend_venv
            and ref.is_invocation
            and not _VENV_RE.search(ref.context)
        ):
            problems.append(
                f"第 {ref.line} 行要跑 `{name}` ⇒ ⇒ ⇒ 它**需要后端 venv 的解释器** "
                f"⇒ ⇒ ⇒ 但上下文没给跑法（`cd pcs-backend` / `--project pcs-backend`）"
                f"⇒ ⇒ ⇒ 照抄会 `ModuleNotFoundError` ⇒ ⇒ ⇒ 闸门根本没启动"
            )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="核对 CLAUDE.md 闸门清单的语义是否与脚本源码一致")
    parser.add_argument("--root", default=None, help="仓库根（默认脚本所在仓库）")
    parser.add_argument("--file", default=None, help="被检查的文档（默认 <root>/CLAUDE.md）")
    parser.add_argument("--list", action="store_true", help="只列出派生出来的事实")
    args = parser.parse_args(argv)

    repo_root = Path(args.root).resolve() if args.root else REPO_ROOT
    path = Path(args.file) if args.file else repo_root / "CLAUDE.md"
    if not path.is_absolute():
        path = repo_root / path

    if not path.is_file():
        print(f"[FAIL] 文档不存在：{path}", file=sys.stderr)
        return 1

    text = path.read_text(encoding="utf-8")
    refs = extract_refs(text)

    if args.list:
        for ref in refs:
            resolved = _paths.resolve(ref.token, repo_root)
            if resolved is None or not _is_gate_script(resolved):
                continue
            facts = derive_facts(resolved)
            print(
                f"{ref.line}: {ref.token} → {resolved.relative_to(repo_root)} · "
                f"退出码可信={facts.has_nonzero_exit} · 需后端venv={facts.needs_backend_venv}"
            )
        return 0

    print(f"=== CLAUDE.md 闸门清单语义核对（{len(refs)} 处引用）")
    problems = check_text(text, repo_root)
    for problem in problems:
        print(f"[FAIL] {problem}", file=sys.stderr)
    if problems:
        print(
            "[FAIL] CLAUDE.md 里关于闸门脚本的说法与脚本源码**对不上** ⇒ ⇒ ⇒ "
            "照着错话跑 ⇒ ⇒ ⇒ 闸门假绿",
            file=sys.stderr,
        )
        return 1
    print("[OK]   闸门清单的判据形态与运行环境都与脚本源码一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
