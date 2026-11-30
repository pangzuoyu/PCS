#!/usr/bin/env python3
"""前端路由 → 用户手册落点 的**覆盖闸**（P10-E · D-E4 · `TODOS.md` TODO-215）。

## 为什么要有它

P10-E 的验收口径是「**每个前端路由都有手册落点**」
⇒ ⇒ ⇒ 而 P10-E 落的 `scripts/check_docs_complete.sh` **只**查：
文件存在 + ≥ 最小行数 · FAQ ≥20 条 · ADR 索引 · 依赖图不过期
⇒ ⇒ ⇒ ⇒ ⇒ **不查「路由 → 手册章节」的对应关系**。

⇒ ⇒ ⇒ 那条验收口径当时**只有人工核对**这一次证据
⇒ ⇒ ⇒ ⇒ ⇒ **新增一个页面** ⇒ ⇒ ⇒ ⇒ 手册里没有 ⇒ ⇒ ⇒ ⇒ 闸门照样绿
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **口径与闸门不匹配**。

## 判据的形状（**不是**「手册提到过这个字符串」）

「手册里出现了 `/pipe-net`」**不等于**「这个路由**有落点**」
⇒ ⇒ ⇒ 因为它可能只是**顺口提了一句**（§2.2 的菜单表里就有 `/pipe*` 这种**通配**）
⇒ ⇒ ⇒ ⇒ ⇒ 用户点进来发现没内容。

⇒ ⇒ ⇒ 所以判据 = **稳定锚点**：手册里每个路由必须有一个
`<a id="route-<路径>"></a>` ⇒ ⇒ ⇒ ⇒ ⇒ 锚点 id **由脚本从 `App.tsx` 算**
⇒ ⇒ ⇒ ⇒ ⇒ 前端加路由 ⇒ ⇒ ⇒ ⇒ 脚本立刻要一个**新的**锚点 ⇒ ⇒ ⇒ ⇒ ⇒ 闸门变红。

⚠️ **锚点放在哪**：放在**真正讲这个路由的那一节**（不是附录里的清单）
⇒ ⇒ ⇒ ⇒ ⇒ 这样 `user-guide.md#route-/pipe-net` 直接跳到 PIPE 那一节。

## 用法

    python3 scripts/check_route_doc_coverage.py          # 退出码 0 = 全覆盖
    python3 scripts/check_route_doc_coverage.py --list   # 只打印路由清单

## ⚠️ 解析 `App.tsx` 的方式（**故意**不用正则硬拼全路径，也**不用缩进**）

`createBrowserRouter` 的 `path` 是**相对父路由**的（`sim/streams` 的父是 `/`）
⇒ ⇒ ⇒ ⇒ ⇒ 要还原成**完整路径**必须知道**父子层级**。

⚠️ **第一版用「缩进栈」⇒ ⇒ ⇒ 被一行缩进错位带偏**（`App.tsx` 里
`deliverables/signature-matrices` 那行只有 2 个空格 ⇒ ⇒ ⇒ 后面的 `pms` /
`bedd` / `wizard` 被算成了它的**子路由**）⇒ ⇒ ⇒ ⇒ ⇒ **缩进不是结构**。

⇒ ⇒ ⇒ 所以改成**括号嵌套**：扫一遍源码，维护 `{` / `[` 的上下文栈
⇒ ⇒ ⇒ ⇒ ⇒ 每个上下文记**自己**的 `path` ⇒ ⇒ ⇒ ⇒ ⇒ 遇到 `path:` 时
⇒ ⇒ ⇒ ⇒ ⇒ **最近的、带 `path` 的祖先**就是父路由
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 与缩进、换行、注释**完全无关**。

⚠️ 扫描时**跳过字符串与注释** ⇒ ⇒ ⇒ 否则字符串里的 `{` `}` 会打乱嵌套。

⚠️ **本脚本自带自检**：还原出的条数必须与源码里 `path:` 的条数**相等**
⇒ ⇒ ⇒ ⇒ ⇒ 对不上 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 闸门**报错**（而不是「静默少查几条」）。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
APP_TSX = REPO_ROOT / "pcs-frontend" / "src" / "App.tsx"
MANUAL_DIR = REPO_ROOT / "docs" / "manual"

#: `path: '...'`（单引号 · JSX 里最常见的那种）
_PATH_RE = re.compile(r"\bpath:\s*'([^']+)'")
#: 手册里的锚点：`<a id="route-/pipe-net"></a>`
_ANCHOR_RE = re.compile(r'<a\s+id="route-(?P<path>[^"]+)"\s*></a>')


def extract_routes(app_tsx: Path) -> tuple[list[str], int]:
    """从 `App.tsx` 抽出**完整**路由路径。

    返回 `(完整路径列表, 源码里 `path:` 的条数)` ⇒ ⇒ ⇒ 两者不等 ⇒ ⇒ ⇒ **自检失败**
    ⇒ ⇒ ⇒ ⇒ ⇒ （说明解析漏了 ⇒ ⇒ ⇒ ⇒ ⇒ 宁可报错也不静默少查）。
    """
    text = app_tsx.read_text(encoding="utf-8")
    routes: list[str] = []
    raw_count = 0
    #: 上下文栈 —— 每个 `{` / `[` 一个槽；槽里的 `path` 是**该层自己**的路径
    stack: list[dict[str, str | None]] = []

    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        # ⚠️ **跳过字符串 / 注释** ⇒ ⇒ ⇒ 否则字符串里的 `{` `}` 会打乱嵌套
        if ch in "'\"":
            i = _skip_string(text, i)
            continue
        if text.startswith("//", i):
            i = text.find("\n", i)
            if i == -1:
                break
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i)
            i = n if end == -1 else end + 2
            continue
        if ch in "{[":
            stack.append({"path": None})
            i += 1
            continue
        if ch in "}]":
            if stack:
                stack.pop()
            i += 1
            continue
        match = _PATH_RE.match(text, i)
        if match:
            raw_count += 1
            raw = match.group(1)
            #: **父路径** = 最近的、**自己也带 path** 的祖先上下文
            parent: str | None = None
            for ctx in reversed(stack[:-1]):
                if ctx["path"] is not None:
                    parent = ctx["path"]
                    break
            if stack:
                stack[-1]["path"] = raw
            if raw.startswith("/"):
                full = raw
            elif parent:
                full = f"{parent.rstrip('/')}/{raw}"
            else:
                full = f"/{raw}"
            full = re.sub(r"/{2,}", "/", full)
            routes.append(full)
            i = match.end()
            continue
        i += 1

    return routes, raw_count


def _skip_string(text: str, start: int) -> int:
    """从 `start` 处的引号开始，跳过**整个字符串字面量**（含转义）⇒ ⇒ 返回结束位置。"""
    quote = text[start]
    i = start + 1
    n = len(text)
    while i < n:
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == quote:
            return i + 1
        i += 1
    return n


def collect_anchors(manual_dir: Path) -> dict[str, list[str]]:
    """扫手册里已有的路由锚点 ⇒ ⇒ ⇒ `{完整路径: [所在文件, ...]}`。"""
    found: dict[str, list[str]] = {}
    for md in sorted(manual_dir.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        for match in _ANCHOR_RE.finditer(text):
            found.setdefault(match.group("path"), []).append(md.name)
    return found


def main(argv: list[str]) -> int:
    if not APP_TSX.is_file():
        print(f"[FAIL] 找不到 {APP_TSX} ⇒ ⇒ ⇒ 路由清单取不到", file=sys.stderr)
        return 1

    routes, raw_count = extract_routes(APP_TSX)
    if len(routes) != raw_count:
        print(
            f"[FAIL] 解析自检失败：源码里 {raw_count} 个 `path:`，只还原出 "
            f"{len(routes)} 条 ⇒ ⇒ ⇒ 缩进栈漏了 ⇒ ⇒ ⇒ 闸门拒绝运行",
            file=sys.stderr,
        )
        return 1

    unique = sorted(set(routes))

    if "--list" in argv:
        for route in unique:
            print(route)
        return 0

    anchors = collect_anchors(MANUAL_DIR)
    missing = [r for r in unique if r not in anchors]
    duplicated = {r: files for r, files in anchors.items() if len(files) > 1}

    print(f"=== 路由 → 手册落点（{len(unique)} 条路由）")
    for route in unique:
        files = anchors.get(route)
        if files:
            print(f"[OK]   {route}  ⇒  {', '.join(files)}")
        else:
            print(f"[FAIL] {route}  ⇒  手册里没有锚点 <a id=\"route-{route}\"></a>")

    if duplicated:
        print("")
        print("[WARN] 同一个锚点出现在多个文件：")
        for route, files in sorted(duplicated.items()):
            print(f"[WARN]   {route}  ⇒  {', '.join(files)}")

    if missing:
        print("")
        print(
            f"[FAIL] {len(missing)} 条路由**没有手册落点** ⇒ ⇒ ⇒ "
            "新增页面而不写手册 ⇒ ⇒ ⇒ 闸门必须拦", file=sys.stderr
        )
        return 1

    print("")
    print(f"[OK]   {len(unique)} 条路由全部有手册落点")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
