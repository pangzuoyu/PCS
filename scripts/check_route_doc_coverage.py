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
⇒ ⇒ ⇒ ⇒ 这样 `user-guide.md#route-/pipe-net` 直接跳到 PIPE 那一节。

## ⚠️ 解析 `App.tsx` 的方式（**不用缩进**，也不用正则硬拼全路径）

`createBrowserRouter` 的 `path` 是**相对父路由**的（`sim/streams` 的父是 `/`）
⇒ ⇒ ⇒ ⇒ ⇒ 要还原成**完整路径**必须知道**父子层级**。

⚠️ **第一版用「缩进栈」⇒ ⇒ ⇒ 被一行缩进错位带偏**（`App.tsx` 里
`deliverables/signature-matrices` 那行只有 2 个空格 ⇒ ⇒ ⇒ 后面的 `pms` /
`bedd` / `wizard` 被算成了它的**子路由**）⇒ ⇒ ⇒ ⇒ ⇒ **缩进不是结构**。

⇒ ⇒ ⇒ 所以改成**括号嵌套**：扫一遍源码，维护 `{` / `[` 的上下文栈
⇒ ⇒ ⇒ ⇒ ⇒ 每个上下文记**自己**的 `path` ⇒ ⇒ ⇒ ⇒ ⇒ 遇到 `path:` 时
⇒ ⇒ ⇒ ⇒ ⇒ **最近的、带 `path` 的祖先**就是父路由
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 与缩进、换行、注释**完全无关**。

⚠️ **取值要认三种引号**：`'…'` · `"…"` · `` `…` ``（无插值的模板字面量）
⇒ ⇒ ⇒ ⇒ ⇒ **只认单引号 ⇒ ⇒ ⇒ 双引号写的路由会被静默漏掉** ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ 而「漏掉」= **闸门假绿**（那条路由**不要求**手册有锚点）⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⚠️ **取不到字面量值 ⇒ ⇒ ⇒ 响亮失败**（不是「当作没有」）
⇒ ⇒ ⇒ ⇒ ⇒ 例如 `path: SOME_CONST` / `` path: `tpl-${x}` ``
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⚠️ **自检必须独立**：`path:` **键**的个数（在**去字符串 / 去注释**后的源码上数）
⇒ ⇒ ⇒ 与**成功取到值**的条数**分别统计** ⇒ ⇒ ⇒ ⇒ ⇒ 两者不等 ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **报错**（不是「静默少查几条」）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⚠️ ⚠️ **第一版的自检是恒真的**（`raw_count` 与 `routes` 在同一分支里成对自增
⇒ ⇒ ⇒ ⇒ ⇒ 永远相等 ⇒ ⇒ ⇒ ⇒ ⇒ 自检从来没触发过 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **本条教训已进 buglog（bug-2247）** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

## 用法

    python3 scripts/check_route_doc_coverage.py          # 退出码 0 = 全覆盖
    python3 scripts/check_route_doc_coverage.py --list   # 只打印路由清单
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
APP_TSX = REPO_ROOT / "pcs-frontend" / "src" / "App.tsx"
MANUAL_DIR = REPO_ROOT / "docs" / "manual"

#: `path:` **键**（独立统计用 ⇒ ⇒ ⇒ 不依赖取值是否成功）
_PATH_KEY_RE = re.compile(r"\bpath\s*:")
#: 手册里的锚点：`<a id="route-/pipe-net"></a>`
_ANCHOR_RE = re.compile(r'<a\s+id="route-(?P<path>[^"]+)"\s*></a>')


class ParseProblem(Exception):
    """源码里有一个 `path:` 键**取不到字面量值** ⇒ ⇒ ⇒ 必须响亮失败。"""

    def __init__(self, line_no: int, detail: str) -> None:
        super().__init__(f"第 {line_no} 行：{detail}")
        self.line_no = line_no
        self.detail = detail


def _blank(text: str) -> str:
    """把**字符串与注释**换成等长空格 ⇒ ⇒ ⇒ 保留列号 ⇒ ⇒ ⇒ 便于定位。"""
    out = list(text)
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in "'\"":
            j = _skip_string(text, i)
            for k in range(i, j):
                out[k] = " "
            i = j
            continue
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j == -1 else j
            for k in range(i, j):
                out[k] = " "
            i = j
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i)
            j = n if end == -1 else end + 2
            for k in range(i, j):
                out[k] = " "
            i = j
            continue
        i += 1
    return "".join(out)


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


def _read_literal(text: str, start: int) -> tuple[str, int]:
    """从 `start` 读一个**字面量** ⇒ ⇒ ⇒ 返回 `(值, 结束位置)`。

    ⚠️ **只认三种**：`'…'` · `"…"` · `` `…` ``（无插值）
    ⇒ ⇒ ⇒ 取不到 ⇒ ⇒ ⇒ 抛 `ParseProblem`（**不猜**）。
    """
    n = len(text)
    i = start
    while i < n and text[i] in " \t":
        i += 1
    if i >= n:
        raise ParseProblem(text.count("\n", 0, start) + 1, "`path:` 后面没有值")
    ch = text[i]
    if ch not in "'\"`":
        raise ParseProblem(
            text.count("\n", 0, start) + 1,
            f"`path:` 的值不是字面量（是 {ch!r}）⇒ ⇒ ⇒ 静态解析不出来",
        )
    end = _skip_string(text, i)
    raw = text[i + 1 : end - 1]
    if ch == "`" and "${" in raw:
        raise ParseProblem(
            text.count("\n", 0, start) + 1,
            "`path:` 的值是**带插值**的模板字面量 ⇒ ⇒ ⇒ 静态解析不出来",
        )
    return raw, end


def extract_routes(app_tsx: Path) -> tuple[list[str], int]:
    """从 `App.tsx` 抽出**完整**路由路径。

    返回 `(完整路径列表, 源码里 `path:` **键**的个数)`
    ⇒ ⇒ ⇒ 两者不等 ⇒ ⇒ ⇒ **解析漏了** ⇒ ⇒ ⇒ ⇒ ⇒ 宁可报错也不静默少查
    ⇒ ⇒ ⇒ ⇒ ⇒ （第一版这两个数在**同一个分支**里成对自增 ⇒ ⇒ ⇒ ⇒ ⇒ 恒真 ⇒ ⇒ ⇒ ⇒ ⇒ 自检形同虚设）。
    """
    text = app_tsx.read_text(encoding="utf-8")
    #: ⚠️ **独立统计键数** —— 在**去字符串 / 去注释**后的源码上数
    #: ⇒ ⇒ ⇒ 这一步**不依赖**取值成功 ⇒ ⇒ ⇒ ⇒ ⇒ 才是真的自检
    key_count = len(_PATH_KEY_RE.findall(_blank(text)))

    routes: list[str] = []
    #: 上下文栈 —— 每个 `{` / `[` 一个槽；槽里的 `path` 是**该层自己**的路径
    stack: list[dict[str, str | None]] = []

    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in "'\"":
            i = _skip_string(text, i)
            continue
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j == -1 else j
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
        match = _PATH_KEY_RE.match(text, i)
        if match:
            raw, i = _read_literal(text, match.end())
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
            continue
        i += 1

    return routes, key_count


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

    try:
        routes, key_count = extract_routes(APP_TSX)
    except ParseProblem as exc:
        print(f"[FAIL] {APP_TSX}：{exc}", file=sys.stderr)
        print(
            "       ⇒ ⇒ ⇒ 路由表里出现了**静态解析不出来**的 `path:` ⇒ ⇒ ⇒ "
            "闸门拒绝运行（不是「当作没有这条路由」）",
            file=sys.stderr,
        )
        return 1

    if len(routes) != key_count:
        print(
            f"[FAIL] 解析自检失败：源码里 {key_count} 个 `path:` 键，"
            f"只还原出 {len(routes)} 条 ⇒ ⇒ ⇒ 解析器漏了 ⇒ ⇒ ⇒ 闸门拒绝运行",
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
