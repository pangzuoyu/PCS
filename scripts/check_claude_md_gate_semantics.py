#!/usr/bin/env python3
"""`CLAUDE.md` 闸门清单里每条脚本的**判据形态**必须与脚本源码一致（bug-2363 · v2）。

## v1 的残余边界（v2 要治的那条）

⚠️ **v1 用「手写短语表」认免责措辞**（`_DISCLAIMER_RE`）⇒ ⇒ ⇒
**换个说法就可能漏** ⇒ ⇒ ⇒ ⇒ 漏掉的方向恰恰最危险：

> 脚本**能**退非零（`return 1`）· 文档却说「退出码不可信」
> ⇒ ⇒ ⇒ ⇒ 那条标注**教人忽略一个真的判据** ⇒ ⇒ ⇒ ⇒ **真回归会被放过**。

⇒ ⇒ ⇒ ⇒ 病根不是「短语表不够长」⇒ ⇒ ⇒ ⇒ 而是「**判据形态由散文承载**」
⇒ ⇒ ⇒ ⇒ 散文**必然**会被改写 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **机器判据抓不住改写后的散文**。

## ✅ v2 的处置：**判据形态改由规范标注承载**（闭集 · 由本守卫拥有）

| 标注 | 含义 | 对应的源码事实 |
|---|---|---|
| `〔判据=退出码〕` | 该脚本的**退出码就是判据** | `has_nonzero_exit` = 真 |
| `〔判据=读输出〕` | 该脚本**退不出非零** ⇒ ⇒ ⇒ 必须逐条读输出 | `has_nonzero_exit` = 假 |
| `〔env=backend-venv〕` | 必须用**后端 venv 的解释器**跑 | `needs_backend_venv` = 真 |
| `〔env=any〕` | 解释器 / 目录随意 | `needs_backend_venv` = 假 |

⇒ ⇒ ⇒ 标注**逐条对着源码核对** ⇒ ⇒ ⇒ 标错 / 漏标立刻打红
⇒ ⇒ ⇒ ⇒ 而「换个说法」**不再可能**（没有说法了 · 只有闭集标注）。

⚠️ **范围**：只核对**带定界标记**的闸门清单段落
（`<!-- GATE-LIST:BEGIN -->` … `<!-- GATE-LIST:END -->`）
⇒ ⇒ ⇒ 「哪一段是闸门清单」也是机器可定的 ⇒ ⇒ ⇒ 不是一句人话
⇒ ⇒ ⇒ ⇒ 标记缺失 ⇒ ⇒ ⇒ 判失败（防「删掉标记 ⇒ 守卫空跑 ⇒ 假绿」）。

## 派生两条事实（**只看源码**）

| 事实 | 怎么派生 | 含义 |
|---|---|---|
| `has_nonzero_exit` | Python：`return <非零>` / `sys.exit(<非零>)` / `SystemExit(<非零>)`；Shell：`set -e` 或 `exit <非零>` | **退出码是不是判据** |
| `needs_backend_venv` | Python：import 了 `app` 包（或后端目录下的第三方库）；Shell：调了 `python`/`pytest` 却**没有**自给自足（`uv run` / 自己 `cd`） | **必须用后端 venv 的解释器吗** |

## 规则

- **S1**：闸门清单段落里的每条闸门脚本**必须**带齐两个标注 ⇒ ⇒ ⇒ 漏标 = 判据没被机器管；
- **S2**：`〔判据=…〕` 必须与 `has_nonzero_exit` 一致；
- **S3**：`〔env=…〕` 必须与 `needs_backend_venv` 一致；
- **S4**：闸门脚本的**那几行**里不许出现判据散文（概念词）⇒ ⇒ ⇒ 判据只能由标注承载；
- **S5**：脚本需要后端 venv 时，调用它的上下文**必须**给出后端 venv 的跑法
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

#: 闸门清单段落的**定界标记**（写在文档里）⇒ ⇒ ⇒ 范围机器可定
GATE_BEGIN = "<!-- GATE-LIST:BEGIN -->"
GATE_END = "<!-- GATE-LIST:END -->"

#: 规范标注（**闭集** · 由本守卫拥有）⇒ ⇒ ⇒ 判据形态不再由散文承载
_ANN_VERDICT_RE = re.compile(r"〔判据=(退出码|读输出)〕")
_ANN_ENV_RE = re.compile(r"〔env=(backend-venv|any)〕")
#: 任何标注（扫概念词前先摘掉 ⇒ ⇒ ⇒ 标注本身不算散文）
_ANNOTATION_RE = re.compile(r"〔[^〕]*〕")

#: 「判据形态」的**概念词** ⇒ ⇒ ⇒ 清单里**只允许**出现在规范标注里
#: ⚠️ 这是一张**手写**的词表 ⇒ ⇒ ⇒ 它漏了只影响「文档质量」
#: ⇒ ⇒ ⇒ ⇒ **机器判据永远以标注为准** ⇒ ⇒ ⇒ ⇒ 不会造成闸门假绿。
_CONCEPT_WORD_RE = re.compile(
    r"退出码|返回码|状态码|非零码|退出状态|\bRC\b|exit\s*code|status\s*code|exit\s*0|RC\s*0"
)

#: 「用后端 venv 的解释器跑」的几种写法
_VENV_RE = re.compile(
    r"cd\s+(\./)?pcs-backend\b|--project\s+pcs-backend\b|pcs-backend/\.venv/bin/python"
)

#: 一行是不是**真的在调用**某个脚本 ⇒ ⇒ ⇒ 只在调用处才谈得上「怎么跑 / 怎么判」
_INVOCATION_RE = re.compile(r"(?:^|[\s;&|(\[{「（【=，、：])(?:bash|python3?|uv|node)\s")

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
    """去掉 markdown 强调 / 代码标记 ⇒ ⇒ ⇒ 否则 `**〔判据=退出码〕**` 匹配不到。"""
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


def extract_sections(text: str) -> list[tuple[int, int]]:
    """抽出所有闸门清单段落的（起, 止）行号（1 基 · 闭区间）。"""
    sections: list[tuple[int, int]] = []
    start: int | None = None
    for lineno, line in enumerate(text.splitlines(), start=1):
        if GATE_BEGIN in line:
            start = lineno
        elif GATE_END in line and start is not None:
            sections.append((start, lineno))
            start = None
    return sections


def _concept_hits(context: str) -> list[str]:
    """上下文里（**摘掉标注之后**）出现的判据概念词。"""
    stripped = _ANNOTATION_RE.sub("", context)
    return [match.group(0) for match in _CONCEPT_WORD_RE.finditer(stripped)]


def check_text(text: str, repo_root: Path, *, allow_empty: bool = False) -> list[str]:
    """检查一份文档正文 ⇒ 返回问题清单（空 = 过）。

    ⚠️ `allow_empty` 是**测试用的缝隙**（默认关）⇒ ⇒ ⇒ 它存在的唯一目的是
    让「变异自证」能把「空跑判失败」这条判据**改松** ⇒ ⇒ ⇒ 从而证明那条判据
    **真的在管**（不是「反正绿的」）。
    """
    problems: list[str] = []
    sections = extract_sections(text)
    if not sections:
        # ⚠️ **空跑 = 假绿** ⇒ ⇒ ⇒ 没有闸门清单段落 ⇒ ⇒ ⇒ 判失败（不是「通过」）
        if not allow_empty:
            problems.append(
                "文档里**没有闸门清单段落**（定界标记 `<!-- GATE-LIST:BEGIN -->` 缺失）"
                "⇒ ⇒ ⇒ 守卫空跑 ⇒ ⇒ ⇒ 判失败"
            )
        return problems

    refs = extract_refs(text)

    # ---- S5（全文档）：要后端 venv 的脚本 ⇒ ⇒ ⇒ 调用上下文必须给出跑法 ----
    for ref in refs:
        resolved = _paths.resolve(ref.token, repo_root)
        if resolved is None or not _is_gate_script(resolved):
            continue
        facts = derive_facts(resolved)
        if (
            facts.needs_backend_venv
            and ref.is_invocation
            and not _VENV_RE.search(ref.context)
        ):
            problems.append(
                f"第 {ref.line} 行要跑 `{facts.path.name}` ⇒ ⇒ ⇒ 它**需要后端 venv 的解释器** "
                f"⇒ ⇒ ⇒ 但上下文没给跑法（`cd pcs-backend` / `--project pcs-backend`）"
                f"⇒ ⇒ ⇒ 照抄会 `ModuleNotFoundError` ⇒ ⇒ ⇒ 闸门根本没启动"
            )

    for start, end in sections:
        section_refs = [ref for ref in refs if start <= ref.line <= end]
        checked: list[tuple[DocRef, ScriptFacts]] = []
        for ref in section_refs:
            resolved = _paths.resolve(ref.token, repo_root)
            if resolved is None or not _is_gate_script(resolved):
                continue
            checked.append((ref, derive_facts(resolved)))

        if not checked:
            problems.append(
                f"第 {start}–{end} 行的闸门清单段落里**一条闸门脚本都没解析到**"
                f"⇒ ⇒ ⇒ 空跑 ⇒ ⇒ ⇒ 判失败"
            )
            continue

        for ref, facts in checked:
            name = facts.path.name
            verdict = _ANN_VERDICT_RE.search(ref.context)
            env = _ANN_ENV_RE.search(ref.context)

            # ---- S1：标注齐全 ----
            if verdict is None or env is None:
                missing = []
                if verdict is None:
                    missing.append("〔判据=…〕")
                if env is None:
                    missing.append("〔env=…〕")
                problems.append(
                    f"第 {ref.line} 行的 `{name}` **缺规范标注** {'、'.join(missing)}"
                    f"⇒ ⇒ ⇒ 判据形态没有机器判据 ⇒ ⇒ ⇒ 漂了没人发现 ⇒ ⇒ ⇒ 闸门假绿"
                )
                continue

            # ---- S2：判据形态与源码一致 ----
            expect_verdict = "退出码" if facts.has_nonzero_exit else "读输出"
            if verdict.group(1) != expect_verdict:
                problems.append(
                    f"第 {ref.line} 行的 `{name}` 标着〔判据={verdict.group(1)}〕"
                    f"⇒ ⇒ ⇒ 而源码{'有' if facts.has_nonzero_exit else '没有'}非零退出路径"
                    f"⇒ ⇒ ⇒ 正确标注是〔判据={expect_verdict}〕"
                )

            # ---- S3：运行环境与源码一致 ----
            expect_env = "backend-venv" if facts.needs_backend_venv else "any"
            if env.group(1) != expect_env:
                problems.append(
                    f"第 {ref.line} 行的 `{name}` 标着〔env={env.group(1)}〕"
                    f"⇒ ⇒ ⇒ 而源码{'要' if facts.needs_backend_venv else '不要'}后端 venv"
                    f"⇒ ⇒ ⇒ 正确标注是〔env={expect_env}〕"
                )

            # ---- S4：判据只能由标注承载（散文里不许出现判据说法）----
            hits = _concept_hits(ref.context)
            if hits:
                problems.append(
                    f"第 {ref.line} 行的 `{name}` 旁边出现判据散文「{'、'.join(hits)}」"
                    f"⇒ ⇒ ⇒ 判据形态**只能**由〔判据=…〕标注承载"
                    f"⇒ ⇒ ⇒ 散文会漂 ⇒ ⇒ ⇒ 而标注是机器核对的 ⇒ ⇒ ⇒ 两者会打架"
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
            verdict = _ANN_VERDICT_RE.search(ref.context)
            env = _ANN_ENV_RE.search(ref.context)
            print(
                f"{ref.line}: {ref.token} → {resolved.relative_to(repo_root)} · "
                f"退出码可信={facts.has_nonzero_exit} · 需后端venv={facts.needs_backend_venv} · "
                f"标注={verdict.group(1) if verdict else '—'} / {env.group(1) if env else '—'}"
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
