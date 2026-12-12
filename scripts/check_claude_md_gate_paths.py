#!/usr/bin/env python3
"""`CLAUDE.md` 里提到的**每个脚本路径**都必须真实存在（TODO-285）。

## 为什么要有它

批末闸门清单写在 `CLAUDE.md` 里 ⇒ ⇒ ⇒ 而那份清单是**手抄**的
⇒ ⇒ ⇒ 手抄就会漂 ⇒ ⇒ ⇒ ⇒ 漂了之后「照着跑」会得到
`No such file or directory` ⇒ ⇒ ⇒ ⇒ ⇒ **闸门看起来跑过了，什么都没查**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **假绿**。

⚠️ **真实发生过的形状**（2026-12-12 · TODO-285）：清单里写
`pcs-backend/scripts/check_sast.py` 与
`pcs-backend/scripts/scan_image_vulns.py --image <tag>`
⇒ ⇒ ⇒ 而这两个文件**只在仓库根 `scripts/`** ⇒ ⇒ ⇒ ⇒ 照抄 ⇒ ⇒ ⇒
`No such file or directory` ⇒ ⇒ ⇒ ⇒ ⇒ **闸门形同虚设**。

⚠️ **关键**：这份清单**不是**从仓库里读出来的 ⇒ ⇒ ⇒ 所以
**清单里每条路径都必须由一条守卫核对存在性** ⇒ ⇒ ⇒ 本脚本就是那条守卫。

## 判据的形状

**清单本身是唯一真相源** ⇒ ⇒ ⇒ 本脚本**从 `CLAUDE.md` 里把路径抽出来**
（不另维护一份清单 ⇒ ⇒ ⇒ ⇒ 否则就是「两份真相源」）
⇒ ⇒ ⇒ ⇒ 抽到 **0 条** ⇒ ⇒ ⇒ ⇒ **判失败**（不是「通过」）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 空跑 = 假绿。

每条路径按**两种口径**解析（`CLAUDE.md` 里的写法本来就有两种）：

1. **带目录**（`scripts/x.py` / `pcs-backend/scripts/x.py` / `app/services/y.py`）
   ⇒ ⇒ ⇒ 依次试 `<仓库根>/<路径>` 与 `<仓库根>/pcs-backend/<路径>`
   ⇒ ⇒ ⇒ 两个都找不到 ⇒ **失败**。
2. **裸文件名**（`check_sast.py`）⇒ ⇒ ⇒ 在**受控的若干目录**里递归找
   ⇒ ⇒ ⇒ 一个都没有 ⇒ **失败**。

⚠️ **为什么带目录的也要试 `pcs-backend/`**：清单里
`cd pcs-backend && bash scripts/pytest_pg.sh` 是**后端相对**写法
⇒ ⇒ ⇒ 而 `bash scripts/check_docs_complete.sh` 是**仓根相对**写法
⇒ ⇒ ⇒ ⇒ 两套口径混在同一份文档里 ⇒ ⇒ ⇒ ⇒ 守卫必须都认。

## 用法

    python3 scripts/check_claude_md_gate_paths.py          # 退出码 0 = 过
    python3 scripts/check_claude_md_gate_paths.py --list   # 只列抽到的路径
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

#: 仓库根（`scripts/` 的上一级）
REPO_ROOT = Path(__file__).resolve().parents[1]

#: **脚本类**扩展名（`.md` 之类的文档引用不在本守卫范围内）
_SCRIPT_EXT_RE = re.compile(r"\.(?:py|sh)\Z")

#: 路径 token：`[A-Za-z0-9_][A-Za-z0-9_./+-]*\.(py|sh)` ⇒ ⇒ ⇒ **不吃掉**后面的
#: 行号/锚点（`alembic/env.py:18` / `app/services/lineage.py::lineage_ctx`）
_TOKEN_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_./+-]*\.(?:py|sh)(?![A-Za-z0-9_])")

#: 裸文件名的搜索范围（**白名单** ⇒ ⇒ ⇒ 不全仓 rglob ⇒ ⇒ ⇒ 也不会误命中
#: `.venv` / `node_modules` 里的同名文件）
_BARE_SEARCH_DIRS = (
    "scripts",
    "pcs-backend/scripts",
    "pcs-frontend/scripts",
    "pcs-backend/app",
    "pcs-backend/tests",
    "pcs-backend/alembic",
    "pcs-backend/docs",
)


@dataclass(frozen=True)
class Ref:
    """文档里的一处脚本路径引用。"""

    token: str
    line: int


def extract_refs(text: str) -> list[Ref]:
    """从文档正文里抽出所有脚本路径引用（**保持出现顺序**）。"""
    refs: list[Ref] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for match in _TOKEN_RE.finditer(line):
            refs.append(Ref(token=match.group(0), line=lineno))
    return refs


def _candidate_paths(token: str, repo_root: Path) -> list[Path]:
    """带目录的路径 ⇒ 两种口径的候选落点（仓根 / 后端）。"""
    if "/" not in token:
        return []
    return [repo_root / token, repo_root / "pcs-backend" / token]


def _find_bare(token: str, repo_root: Path) -> Path | None:
    """裸文件名 ⇒ 在**受控目录**里递归找第一个同名文件。"""
    for rel_dir in _BARE_SEARCH_DIRS:
        base = repo_root / rel_dir
        if not base.is_dir():
            continue
        for candidate in base.rglob(token):
            if candidate.is_file():
                return candidate
    return None


def resolve(token: str, repo_root: Path) -> Path | None:
    """解析一条路径 ⇒ 真实存在的文件（找不到 ⇒ `None`）。"""
    if "/" in token:
        for candidate in _candidate_paths(token, repo_root):
            if candidate.is_file():
                return candidate
        return None
    return _find_bare(token, repo_root)


def check_text(text: str, repo_root: Path, *, allow_empty: bool = False) -> list[str]:
    """检查一份文档正文 ⇒ 返回问题清单（空 = 过）。

    ⚠️ `allow_empty` 是**测试用的缝隙**（默认关）⇒ ⇒ ⇒ 它存在的唯一目的是
    让「变异自证」能把「空跑判失败」这条判据**改松** ⇒ ⇒ ⇒ 从而证明那条判据
    **真的在管**（不是「反正绿的」）。
    """
    problems: list[str] = []
    refs = extract_refs(text)
    if not refs:
        # ⚠️ **空跑 = 假绿** ⇒ ⇒ ⇒ 一条都没抽到 ⇒ ⇒ ⇒ 判失败（不是「通过」）
        if not allow_empty:
            problems.append("文档里**一条脚本路径都没抽到** ⇒ ⇒ ⇒ 闸门空跑 ⇒ ⇒ ⇒ 判失败")
        return problems

    seen: dict[str, list[int]] = {}
    for ref in refs:
        seen.setdefault(ref.token, []).append(ref.line)

    for token, linenos in seen.items():
        if resolve(token, repo_root) is None:
            where = "、".join(str(n) for n in linenos)
            problems.append(f"第 {where} 行引用的 `{token}` **在仓库里不存在**")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="核对 CLAUDE.md 里的脚本路径是否存在")
    parser.add_argument("--root", default=None, help="仓库根（默认脚本所在仓库）")
    parser.add_argument("--file", default=None, help="被检查的文档（默认 <root>/CLAUDE.md）")
    parser.add_argument("--list", action="store_true", help="只列出抽到的路径")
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
            print(f"{ref.line}: {ref.token}")
        return 0

    print(f"=== CLAUDE.md 脚本路径存在性（{len(refs)} 处引用）")
    problems = check_text(text, repo_root)
    for problem in problems:
        print(f"[FAIL] {problem}", file=sys.stderr)
    if problems:
        print("[FAIL] CLAUDE.md 里有脚本路径指向**不存在的文件** ⇒ ⇒ ⇒ 照抄会「文件不存在」⇒ ⇒ ⇒ 闸门假绿", file=sys.stderr)
        return 1
    print(f"[OK]   {len(refs)} 处脚本路径引用全部存在")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
