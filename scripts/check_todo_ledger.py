#!/usr/bin/env python3
r"""TODO 台账的**一致性闸**（`TODOS.md` TODO-217）。

## 为什么要有它

`TODOS.md` 瘦身成「正文只留还开着的」+「文末一张已关闭索引表」之后，
台账有**三个**会漂的地方：

| # | 漂法 | 后果 |
|---|---|---|
| 1 | 头部声明的数字与两张表对不上 | 「已关闭 108 条」实际 117 条 ⇒ 声明是假的 |
| 2 | open 表里留着**已关闭**的条目 | 「一眼看完」的那张表骗人 |
| 3 | 归档文件里也有**一张**已关闭索引表 | **两份真相源** ⇒ 手工关条目只改一处 ⇒ 另一处永远是旧的 |

第 3 条是**根源**：`scripts/slim_todos.py` 对两张表都做「合并」
⇒ 「已关闭」这个事实有**两份** ⇒ 谁最后关的、关在哪张表里就没人知道了。
**正解：只留一份**（`TODOS.md` 文末那张 = 唯一真相源），归档只留正文。

## 口径（定死 · 脚本按它算）

- **已关闭** = 文末「已关闭」表里**编号列**匹配 `TODO-\d+[a-z]?` 的行（**去重**）。
  「（批次汇总）」与 `TODO-121~127` 这种**范围行不算编号**（否则同一条数两遍）。
- **还开着** = 正文里**标题以编号开头**的条目（`## TODO-xxx: …`）
  且**不在**已关闭集合里。
  `## 3 · TODO-177 …` 这种**编号不领头**的标题**不算条目**（那是裁决小节）。

头部两个数字**必须由脚本算** ⇒ 不再手写 ⇒ 以后不会漂。

## 闸门判什么（8 条 · 任一不满足 ⇒ 退出码 1）

| # | 检查 |
|---|---|
| C1 | 头部「还开着 N 条」== open 表**行数** |
| C2 | 头部「已关闭 N 条」（**所有**出现处）== closed 表 **unique 编号数** |
| C3 | open 表 ∩ closed 表 = ∅ |
| C4 | closed 表内**没有重复编号** |
| C5 | 正文里真开着的条目 ⇒ **全部**在 open 表里 |
| C6 | open 表每一行 ⇒ 正文里**真有**它（幽灵行 ⇒ 红）|
| C7 | 归档文件**没有**第二张索引表 |
| C8 | 归档正文里的编号 ⇒ **全部**在 closed 表里 |

⚠️ **只断「数量相等」是不够的**（2026-12-01 实测）：open 表 74 行、
正文真开着 74 条 ⇒ 数量**恰好相等** ⇒ 却有 **3 条错位**
（表里是已闭的 060/172/175，正文里却是漏列的 047/048/049）。
⇒ 所以 C5 / C6 断的是**集合**，不是**基数**。

## 用法

    python3 scripts/check_todo_ledger.py          # 退出码 0 = 台账自洽
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "TODOS.md"
ARCHIVE = ROOT / "docs" / "archives" / "TODOS-closed.md"

#: **条目编号**（`TODO-212` / `TODO-197b` / `bug-2253`）
ID_RE = re.compile(r"^(TODO-\d+[a-z]?|bug-\d+[a-z]?)$")
#: **编号开头的标题**（`## TODO-060（原）: …` 也算）
#: ⚠️ **必须带 re.M** ⇒ 否则 `^` 只匹配文件头 ⇒ 只认出**一条**标题
#: ⇒ 「幽灵行」判据会把几十条误报成幽灵（2026-12-01 踩过）
HEAD_ID_RE = re.compile(r"^(#{2,4})\s+`?(TODO-\d+[a-z]?|bug-\d+[a-z]?)\b", re.M)
#: 归档里还有一种老格式：`## ✅ DONE —— TODO-041: …`
#: ⇒ 扫归档时用这个**宽**口径 ⇒ 否则 C8 只看得到一半的归档条目
ARCH_ID_RE = re.compile(
    r"^#{2,4}\s+(?:✅\s*DONE\s*——\s*)?`?(TODO-\d+[a-z]?|bug-\d+[a-z]?)\b", re.M
)
#: 头部两个数字
OPEN_COUNT_RE = re.compile(r"还开着的条目\*\*（(\d+) 条）")
CLOSED_COUNT_RE = re.compile(r"已关闭\*\*的 (\d+) 条")

#: **闭合标记** —— open 条目的正文里出现它 ⇒ ⇒ ⇒ 这条**其实已经闭合**
#: ⇒ ⇒ ⇒ 而索引表（唯一真相源）**没登记** ⇒ ⇒ ⇒ ⇒ 台账漂移。
#:
#: ① `**2026-11-17 关闭 · `cebf48d`**`（修复合入时写的）
#: ② `### ✅ 2026-11-24 · **已裁 + 已落地**`（人裁后落地的裁决小节）
#: ③ `↪️ **已关闭**（2026-11-25 · **P10-J-T1 落地**）`（**条目前置的裁决结论**）
#:    —— 2026-12-02 补：形状③ 让 **TODO-177** 这类「正文第一行就写着已关闭、
#:    下面三段是历史记录」的条目**能被咬到**（此前两种形状都匹配不上它
#:    ⇒ ⇒ ⇒ 它在 open 表里躺了 7 天，闸门一直绿）。
#:
#: ⚠️ **判据只用这三种「带日期 + 动作」的形状** ⇒ ⇒ ⇒ 不碰正文里随便一句
#: 「已落地」（那可能是**兄弟条目**的 ⇒ ⇒ ⇒ 假阳性一片）。
#: ⚠️ **形状③ 必须行首锚定**（`^↪️`）⇒ ⇒ ⇒ 正文里**提到**别人的关闭结论
#: 不会误伤（例：「① **TODO-137 的迁移已关闭**（2026-11-24）」不匹配）。
#: ⚠️ **必须带 `re.M`** ⇒ ⇒ ⇒ 否则 `^` 只匹配**整段开头**
#: ⇒ ⇒ ⇒ `### ✅ <date> · **已裁 + 已落地**` 那个小节**根本匹配不到**。
CLOSED_MARK_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}\s*关闭\s*·"
    r"|^#{3,4}\s*✅\s*\d{4}-\d{2}-\d{2}\s*·.*(?:已裁|已落地|已闭)"
    r"|^↪️\s*\*\*已关闭\*\*\s*（\d{4}-\d{2}-\d{2}",
    re.M,
)

#: **明知闭合却仍开着**的条目（正文里提到闭合标记，但**只闭了子项**）
#: ⇒ ⇒ ⇒ 与 `scripts/slim_todos.py` 的 `KEEP_OPEN` **同一份名单**
#: ⇒ ⇒ ⇒ 两条脚本对「哪些条目开着」的口径必须一致。
#:
#: ⚠️ 2026-12-02：`TODO-143` 已闭（迁移 `p10_008` 落地）⇒ ⇒ ⇒ 移出名单
#: ⇒ ⇒ ⇒ 只剩 `TODO-192`（ce-code-review 的 11 条里只闭了 10 条 ⇒ 剩 #9）。
KEEP_OPEN: frozenset[str] = frozenset({"TODO-192"})

OPEN_HEAD = "## 📋 还开着的条目"
OPEN_TABLE_HEAD = "| 编号 | 严重度 | 条目 |"
CLOSED_TABLE_HEAD = "| 编号 | 条目 | 关闭日期 |"
ARCHIVE_INDEX_HEAD = "## 索引"


class ParseProblem(Exception):
    """台账的**结构**跟脚本预期不符 ⇒ 响亮失败（不是「当作没有」）。"""


@dataclass
class Ledger:
    """从 `TODOS.md` + 归档文件里**解析出来**的台账事实。"""

    open_rows: list[str] = field(default_factory=list)
    closed_ids: list[str] = field(default_factory=list)
    closed_raw: list[str] = field(default_factory=list)
    body_ids: list[str] = field(default_factory=list)
    declared_open: int | None = None
    declared_closed: list[int] = field(default_factory=list)
    archive_ids: list[str] = field(default_factory=list)
    archive_has_index: bool = False
    #: open 条目 ⇒ 它**自己**的正文（到下一个 `## ` 标题为止 ⇒ ⇒ ⇒
    #: **不**含文末那张 closed 表）
    body_texts: dict[str, str] = field(default_factory=dict)


def _table_rows(section: str) -> list[tuple[str, str]]:
    """解析一张 markdown 表 ⇒ 返回 [(编号列, 标题列)]。

    ⚠️ **按 `|` 切**（不是按 `" | "`）⇒ 标题末尾是「…）|」（**没有空格**）
    ⇒ 那样的行按 `" | "` 切会变成两段 ⇒ 日期被并进标题 ⇒ 该行被**整行丢掉**
    （2026-12-01 实测丢了 10 行）⇒ 改成：**首格 = 编号 · 末格 = 日期 ·
    中间全拼回标题**。
    """
    rows: list[tuple[str, str]] = []
    for line in section.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        num = cells[0].strip().strip("`")
        if not num or num in ("编号", "---") or set(num) <= set("-"):
            continue
        title = "|".join(cells[1:-1]).strip() if len(cells) > 2 else ""
        rows.append((num, title))
    return rows


def parse_ledger(src_text: str, archive_text: str) -> Ledger:
    """解析台账 ⇒ 解析不了就**响亮失败**（`ParseProblem`）。"""
    led = Ledger()

    # ── open 表 ────────────────────────────────────────────────────────
    if OPEN_HEAD not in src_text:
        raise ParseProblem(f"找不到 open 索引段标题 `{OPEN_HEAD}`")
    start = src_text.index(OPEN_HEAD)
    nxt = src_text.find("\n## ", start + len(OPEN_HEAD))
    open_sec = src_text[start : nxt if nxt > 0 else len(src_text)]
    led.open_rows = [num for num, _ in _table_rows(open_sec)]
    # ⚠️ **行数可以是 0**（全部关完 ⇒ 「还开着 0 条」是合法状态）
    # ⇒ 但**表头必须在** ⇒ 表被删了 / 段被截了 ⇒ 那才叫结构变了
    if OPEN_TABLE_HEAD not in open_sec:
        raise ParseProblem(
            f"open 索引段里**没有表头** `{OPEN_TABLE_HEAD}` ⇒ 结构变了"
        )

    # ── closed 表（文末那张）────────────────────────────────────────────
    if CLOSED_TABLE_HEAD not in src_text:
        raise ParseProblem(f"找不到 closed 表头 `{CLOSED_TABLE_HEAD}`")
    ci = src_text.rindex(CLOSED_TABLE_HEAD)
    closed_sec = src_text[ci:]
    raw = [num for num, _ in _table_rows(closed_sec)]
    led.closed_raw = raw
    led.closed_ids = sorted({n for n in raw if ID_RE.match(n)})

    # ── 正文条目（标题以编号开头）────────────────────────────────────────
    led.body_ids = sorted({m.group(2) for m in HEAD_ID_RE.finditer(src_text)})

    # ── 每条 open 条目**自己**的正文 ─────────────────────────────────────
    # ⚠️ 边界 = **下一个 `## ` 标题** ⇒ ⇒ ⇒ 免得把文末那张 closed 表
    # ⇒ ⇒ ⇒ 算进最后一条的正文里（那会让 C9 误报）。
    _heads = [m for m in HEAD_ID_RE.finditer(src_text)]
    for _i, _m in enumerate(_heads):
        _num = _m.group(2)
        _end = len(src_text)
        for _n in _heads[_i + 1 :]:
            _end = _n.start()
            break
        # 下一个 **同级或更高级**的 `## ` 标题才收尾（`###` 小节属于本条）
        _nxt = re.search(r"^## ", src_text[_m.end() : _end], re.M)
        if _nxt:
            _end = _m.end() + _nxt.start()
        led.body_texts.setdefault(_num, src_text[_m.start() : _end])

    # ── 头部声明的两个数字 ───────────────────────────────────────────────
    mo = OPEN_COUNT_RE.search(src_text)
    if not mo:
        raise ParseProblem("找不到「还开着的条目（N 条）」⇒ 声明句式变了")
    led.declared_open = int(mo.group(1))
    led.declared_closed = [int(x) for x in CLOSED_COUNT_RE.findall(src_text)]
    if not led.declared_closed:
        raise ParseProblem("找不到「已关闭的 N 条」⇒ 声明句式变了")

    # ── 归档文件 ────────────────────────────────────────────────────────
    led.archive_has_index = ARCHIVE_INDEX_HEAD in archive_text
    led.archive_ids = sorted({m.group(1) for m in ARCH_ID_RE.finditer(archive_text)})
    return led


def check(led: Ledger) -> list[str]:
    """⇒ 返回**问题清单**（空 = 自洽）。"""
    problems: list[str] = []
    open_set = set(led.open_rows)
    closed_set = set(led.closed_ids)

    # C1 头部「还开着」== open 表行数
    if led.declared_open != len(led.open_rows):
        problems.append(
            f"C1 头部声明「还开着 {led.declared_open} 条」"
            f"⇒ ⇒ ⇒ 但 open 表有 **{len(led.open_rows)}** 行"
        )

    # C2 头部「已关闭」（所有出现处）== closed 表 unique 编号数
    for n in led.declared_closed:
        if n != len(led.closed_ids):
            problems.append(
                f"C2 头部声明「已关闭 {n} 条」"
                f"⇒ ⇒ ⇒ 但 closed 表有 **{len(led.closed_ids)}** 个唯一编号"
            )

    # C3 已闭不得留在 open 表
    for num in sorted(open_set & closed_set):
        problems.append(f"C3 `{num}` **已关闭**却还在 open 表里 ⇒ ⇒ ⇒ 该移出")

    # C4 closed 表内不得有重复编号
    seen: set[str] = set()
    for num in led.closed_raw:
        if not ID_RE.match(num):
            continue
        if num in seen:
            problems.append(f"C4 closed 表里 `{num}` **出现两次** ⇒ ⇒ ⇒ 编号不是索引")
        seen.add(num)

    # C5 正文里真开着的 ⇒ 全在 open 表
    for num in sorted(set(led.body_ids) - closed_set - open_set):
        problems.append(
            f"C5 `{num}` 正文里**还开着**（标题以编号开头）⇒ ⇒ ⇒ 却**不在** open 表里"
        )

    # C6 open 表每一行 ⇒ 正文里真有
    for num in sorted(open_set - set(led.body_ids)):
        problems.append(f"C6 open 表里的 `{num}` ⇒ ⇒ ⇒ 正文里**没有**它（幽灵行）")

    # C7 归档文件不得有第二张索引表
    if led.archive_has_index:
        problems.append(
            "C7 归档文件里还有**第二张「已关闭」索引表** ⇒ ⇒ ⇒ "
            "两份真相源 ⇒ ⇒ ⇒ 删掉它（唯一真相源 = `TODOS.md` 文末那张）"
        )

    # C8 归档正文里的编号 ⇒ 全在 closed 表
    for num in sorted(set(led.archive_ids) - closed_set):
        problems.append(
            f"C8 归档正文里的 `{num}` ⇒ ⇒ ⇒ **不在** closed 表里 ⇒ ⇒ ⇒ 索引漏了它"
        )

    # C9 ⚠️ **正文已写闭合、却还在 open 表里** ⇒ ⇒ ⇒ 索引漏登记（台账漂移）
    # ⚠️ 这是 C1~C8 **断不了**的盲区（那 8 条只断「表 vs 表」的自洽）
    # ⇒ ⇒ ⇒ 本条断的是「**正文的事实** vs **索引的事实**」。
    for num in sorted(open_set):
        if num in KEEP_OPEN:
            continue
        body = led.body_texts.get(num, "")
        m = CLOSED_MARK_RE.search(body)
        if m:
            problems.append(
                f"C9 `{num}` 正文里写着「{m.group(0)[:40]}」⇒ ⇒ ⇒ "
                "这条**其实已闭合** ⇒ ⇒ ⇒ 却还在 open 表里 ⇒ ⇒ ⇒ "
                "⇒ ⇒ 在文末 closed 表加一行（唯一真相源）"
            )
    return problems


def main() -> int:
    for path in (SRC, ARCHIVE):
        if not path.exists():
            print(f"[FAIL] 找不到 {path}")
            return 1
    try:
        led = parse_ledger(
            SRC.read_text(encoding="utf-8"), ARCHIVE.read_text(encoding="utf-8")
        )
    except ParseProblem as exc:
        print(f"[FAIL] 台账解析失败 ⇒ ⇒ ⇒ {exc}")
        return 1
    problems = check(led)
    if problems:
        print(f"[FAIL] TODO 台账**不自洽**（{len(problems)} 条）：\n")
        for p in problems:
            print(f"  · {p}")
        return 1
    print(
        f"[OK] 台账自洽 · 还开着 {len(led.open_rows)} 条 · "
        f"已关闭 {len(led.closed_ids)} 条 · 归档正文 {len(led.archive_ids)} 条"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
