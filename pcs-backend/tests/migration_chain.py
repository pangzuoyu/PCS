"""迁移链解析 —— 「head 链上最后一次动某条 CHECK 的迁移是哪一条」的机械答案。

## 为什么需要它

`alembic check` 只在你连上的那个库上比对 ORM ↔ DB，**跨库漂移不在它视野里**；
而「迁移改了 CHECK、ORM 没跟上」这类不一致，单测更是永远绿（内存 SQLite 从
metadata 建表，**不跑迁移**）。

⇒ 所以守卫必须**自己**回答：「head 链上，这条 CHECK 现在是由哪条迁移定的？」

## 为什么要按「链」而不是按「文件名」

迁移目录里有 150+ 个文件、revision 名不是时间序（`p10_016` 之后可能插
`p9_xxx`）⇒ 按文件名排序会找错人 ⇒ 必须**从 head 往回走**
（`down_revision` 构成链）。

⚠️ 分叉（merge）迁移的 `down_revision` 是元组 ⇒ 链会断 ⇒ 本模块**只处理
线性链**；遇到分叉时 `chain_from_head()` 抛错（宁可炸，也不要静默给错答案）。
"""

from __future__ import annotations

import ast
import pathlib
import re

VERSIONS_DIR = pathlib.Path(__file__).resolve().parents[1] / "alembic" / "versions"


def _revision_and_down(path: pathlib.Path) -> tuple[str | None, tuple[str, ...]]:
    """读出 `revision` / `down_revision`（元组 = 分叉 ⇒ 全部记下来）。"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    rev: str | None = None
    down: tuple[str, ...] = ()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            value = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names = [node.target.id]
            value = node.value
        else:
            continue
        for name in names:
            if name == "revision":
                try:
                    rev = ast.literal_eval(value)
                except (ValueError, TypeError):
                    rev = None
            elif name == "down_revision":
                try:
                    parsed = ast.literal_eval(value)
                except (ValueError, TypeError):
                    parsed = None
                if isinstance(parsed, str):
                    down = (parsed,)
                elif isinstance(parsed, (tuple, list)):
                    down = tuple(p for p in parsed if isinstance(p, str))
    return rev, down


def migration_files() -> dict[str, pathlib.Path]:
    """`{revision: 文件路径}`。"""
    out: dict[str, pathlib.Path] = {}
    for path in sorted(VERSIONS_DIR.glob("*.py")):
        rev, _ = _revision_and_down(path)
        if rev:
            out[rev] = path
    return out


def chain_from_head() -> list[tuple[str, pathlib.Path]]:
    """从 head 往回的链：`[(revision, 路径), ...]`。

    ⚠️ **head 多于一个就抛错** —— 分叉链会让「最后一次动某条 CHECK 的迁移」
    变得不确定 ⇒ 守卫宁可直接炸，也不要给出一个看起来确定的错答案。

    ⚠️ **分叉（merge）迁移的 `down_revision` 是元组** ⇒ 它的**上游**都算
    「被引用过」（否则那两个上游会**冒充 head**）⇒ 但**链只走单线**
    （元组 ⇒ 不往下走）⇒ 这就是本模块「线性链」的含义。
    """
    files = migration_files()
    downs: dict[str, tuple[str, ...]] = {}
    for rev, path in files.items():
        _, down = _revision_and_down(path)
        downs[rev] = down
    referenced = {d for ds in downs.values() for d in ds}
    heads = sorted(set(files) - referenced)
    if len(heads) != 1:
        raise AssertionError(f"迁移 head 不唯一：{heads} ⇒ 链不确定")
    chain: list[tuple[str, pathlib.Path]] = []
    seen: set[str] = set()
    cur: str | None = heads[0]
    while cur and cur in files and cur not in seen:
        seen.add(cur)
        chain.append((cur, files[cur]))
        parents = downs.get(cur, ())
        cur = parents[0] if len(parents) == 1 else None
    return chain


def latest_touching(
    constraint_name: str, *, code_only: bool = True
) -> tuple[str, pathlib.Path] | None:
    """head 链上**最后一次**提到这条约束名的迁移（`None` = 从没提过）。

    ⚠️ `code_only=True`（默认）= 只认**代码里带引号**的提及
    （`op.create_check_constraint("ck_streams_source_valid", ...)`）⇒
    **docstring 里的提及不算** —— 否则新迁移在文档里解释「这条 CHECK 不动」
    就会被误判成「它动过这条 CHECK」。
    ⚠️ `code_only=False` = 全文提及（兜底：约束名是**动态拼出来**的迁移
    （`f"ck_streams_{col}"`）只能这样找）。
    """
    pattern = re.compile(rf"['\"]{re.escape(constraint_name)}['\"]")
    chain = chain_from_head()
    if code_only:
        for rev, path in chain:
            if pattern.search(path.read_text(encoding="utf-8")):
                return rev, path
        return None
    for rev, path in chain:
        if constraint_name in path.read_text(encoding="utf-8"):
            return rev, path
    return None
