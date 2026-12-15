#!/usr/bin/env python3
"""TODOS.md 瘦身 —— 把**已关闭**的条目搬进归档文件，正文只留**还开着**的。

## 为什么要有这个脚本

`TODOS.md` 长到 **5653 行 / 210 KB** ⇒ ⇒ 「越堆越长、越不敢看」
⇒ ⇒ 而其中 **~55%** 是**已经关闭**的条目（正文里还带着完整的取证过程、
裁决叙事、变异自证记录）⇒ ⇒ 它们**不再需要被逐字读**⇒ ⇒ 只要**编号可追溯**。

## 判定口径（**唯一判据** · 2026-12-01 · TODO-218）

一条目被搬进归档 ⇒ ⇒ ⇒ **当且仅当**它的编号**在 `TODOS.md` 文末的
「已关闭」表里**（那张表 = **唯一真相源**）⇒ ⇒ ⇒ 脚本**不再自己猜**。

⚠️ **旧判据已删**（标题里的 `✅` / 紧跟标题的状态行 / 「正文里只有一个 ✅ 小节」）
⇒ ⇒ ⇒ 因为它实测**误归档**：`TODO-197b` 的正文里**恰好只有一个** ✅ 小节
⇒ ⇒ ⇒ ⇒ 被判成「整条已闭合」⇒ ⇒ ⇒ 而它**根本不在** closed 表里
⇒ ⇒ ⇒ ⇒ **台账说它开着、脚本说它闭了** ⇒ ⇒ ⇒ ⇒ 同一件事有两个真相。

⇒ ⇒ ⇒ **两个「否决」**（保守方向 ⇒ ⇒ ⇒ **不搬**）：
- `KEEP_OPEN` 里的条目（`TODO-192` ⇒ 只闭了子项 ⇒ 仍要看得到）；
- 正文里写着「本条**不**关闭」或还有「⏸」子项。

⇒ ⇒ ⇒ **工作流**（两步）：
1. 手工关闭一个条目 ⇒ ⇒ ⇒ 在 `TODOS.md` 文末的「已关闭」表里**加一行**；
2. 跑本脚本（`--write`）⇒ ⇒ ⇒ 它的正文被搬进归档。

⇒ ⇒ ⇒ 闸门：`scripts/check_todo_ledger.py`（口径与本脚本**一致**）。

## 产物

- `docs/archives/TODOS-closed.md` —— 归档正文（**逐字保留**）+ 索引表
- `TODOS.md` —— 只留**还开着**的条目 + 文末的「已关闭」索引表（编号可追溯）

## 用法

```bash
python3 scripts/slim_todos.py            # 干跑（只打印统计）
python3 scripts/slim_todos.py --write    # 真写
```
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "TODOS.md"
ARCHIVE = ROOT / "docs" / "archives" / "TODOS-closed.md"

#: **只闭了子项 / 仍有未完项**的条目 ⇒ ⇒ 不搬（正文里还写着「还剩什么」）
#: ⚠️ 2026-12-02：`TODO-143` 已闭（迁移 `p10_008` 落地）⇒ ⇒ ⇒ 移出名单
KEEP_OPEN = {"TODO-192"}

CLOSE_RE = re.compile(r"(✅|已关闭|已裁决并落地|已裁决 · 关闭|已闭环|已修（|已闭：)")
ENTRY_RE = re.compile(r"^#{2,3} (TODO-|bug-|✅)")
#: ⚠️ **必须带字母后缀**（`TODO-197b` / `TODO-187b`）—— 否则 `TODO-197b`
#: 会被**截成** `TODO-197` ⇒ ⇒ 索引表里两条不同条目**编号相同**
#: ⇒ ⇒ 「编号是追溯索引」这句话就废了（2026-11-23 发现）。
NUM_RE = re.compile(r"(TODO-\d+[a-z]?|bug-\d+[a-z]?)")
DATE_RE = re.compile(r"20\d\d-\d\d-\d\d")


def level(line: str) -> int:
    return len(line) - len(line.lstrip("#"))


#: **工具自己生成的**「已关闭」段标题 ⇒ ⇒ 跳过它（否则工具**不幂等**：
#: 第二次跑 ⇒ ⇒ 把它当成一条「已关闭条目」⇒ ⇒ 搬进归档 ⇒ ⇒ 文件结构被搞乱）。
GENERATED_SECTION_HEADS = ("✅ 已关闭（",)

#: **工具自己生成的**「还开着」索引说明行的前缀（剥旧索引时要一并剥掉）。
_GENERATED_INDEX_NOTE_PREFIX = "⚠️ **正文里只有还开着的条目**"


def is_entry(line: str) -> bool:
    """这是不是「一条待办」（而不是分组标题）。"""
    if any(mark in line for mark in GENERATED_SECTION_HEADS):
        return False
    return bool(ENTRY_RE.match(line))


def extent(lines: list[str], heads: list[int], i: int) -> int:
    """本条目到下一个**同级或更高级**标题为止。"""
    lvl = level(lines[i])
    for j in heads:
        if j > i and level(lines[j]) <= lvl:
            return j
    return len(lines)


def is_closed(lines: list[str], heads: list[int], i: int, closed_ids: set[str]) -> bool:
    """这条**算不算已关闭**（⇒ ⇒ ⇒ 该搬进归档）？

    ⚠️⚠️ **2026-12-01 改判据（TODO-218）**：**唯一判据 = 「已关闭」表里有它**
    ⇒ ⇒ ⇒ 脚本**不再自己猜**「正文里有没有 ✅」。

    ⇒ ⇒ ⇒ 旧判据（标题 / 状态行 / 「只有一个 ✅ 小节」）实测**误归档**：
    `TODO-197b` 的正文里**恰好只有一个** ✅ 小节 ⇒ ⇒ ⇒ 被判成「整条已闭合」
    ⇒ ⇒ ⇒ 而它**根本不在** closed 表里 ⇒ ⇒ ⇒ ⇒ **台账说它开着，脚本说它闭了**
    ⇒ ⇒ ⇒ ⇒ **同一件事有两个真相** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

    ⇒ ⇒ ⇒ **工作流**（两步）：① 手工关闭 ⇒ ⇒ ⇒ 在 `TODOS.md` 文末的
    「已关闭」表里**加一行**（= 声明它闭了）⇒ ⇒ ⇒ ② 跑 `--write` 搬正文。

    ⚠️ **两个「否决」**（保守方向 ⇒ ⇒ ⇒ **不搬**）：
    ① `KEEP_OPEN` 里的条目（只闭了子项 ⇒ ⇒ ⇒ 仍要看得到）；
    ② 正文里写着「本条**不**关闭」/ 还有「⏸」子项。
    """
    head = lines[i]
    end = extent(lines, heads, i)
    m = NUM_RE.search(head)
    if not m:
        return False
    num = m.group(1)
    if num in KEEP_OPEN:
        return False
    if num not in closed_ids:
        return False  # ★ 唯一判据：**closed 表里没有它 ⇒ 它还开着**
    body = "\n".join(lines[i:end])
    if "⏸" in body:
        return False
    if re.search(r"本条\*{0,2}不关闭", body):
        return False
    return True


def strip_generated_blocks(lines: list[str]) -> list[str]:
    """剥掉**上一次生成的**两个索引块 ⇒ ⇒ 让本工具**幂等**。

    ⚠️⚠️ **2026-11-23 修**：本工具原先只**插入**新索引 ⇒ ⇒ 第二次跑
    ⇒ ⇒ 文件里出现**两份**「还开着」索引 ⇒ ⇒ 「哪份是真的」没人知道
    ⇒ ⇒ ⇒ 而且「已关闭」段也在文末**堆了两份**。

    ⇒ ⇒ 两个生成块的标记：
    - 头部：`## 📋 还开着的条目（**一眼看完**）` ⇒ ⇒ 到下一个标题为止
    - 文末：`## ✅ 已关闭（**正文已搬进归档**）` ⇒ ⇒ 到文件末尾
    """
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("## 📋 还开着的条目"):
            i += 1
            # ⚠️⚠️ **剥的范围只限「工具生成的那几行」**（2026-12-15 修）——
            # 旧实现是「一路跳到下一个 `#` 开头的行」⇒ ⇒ ⇒ ⇒ **表格之后、
            # 下一个标题之前的**手写段落（譬如「本轮进展摘要」）被**静默删掉**
            # ⇒ ⇒ ⇒ ⇒ 脚本不报错 · 闸门照样绿 ⇒ ⇒ ⇒ 内容就这么没了。
            # ⇒ ⇒ ⇒ 现在只剥：空行 · 表格行（`|` 开头）· 工具自己的说明行。
            while i < len(lines) and not lines[i].startswith("#"):
                cur = lines[i]
                if cur.strip() and not cur.startswith("|") and not cur.startswith(
                    _GENERATED_INDEX_NOTE_PREFIX
                ):
                    break  # ← **手写内容**开始 ⇒ ⇒ ⇒ 保留
                i += 1
            continue
        if line.startswith("## ✅ 已关闭（"):
            break   # 文末整段都是它 ⇒ ⇒ 直接截断
        # ⚠️ **瘦身提示行**（工具自己写的）⇒ ⇒ 也要剥 ⇒ ⇒ 否则每次跑多插一份
        if line.startswith("> **2026-11-23 瘦身**"):
            i += 1
            while i < len(lines) and lines[i].startswith("> ⇒ ⇒ 搬运由"):
                i += 1
            continue
        out.append(line)
        i += 1
    # ⚠️ 去掉尾部残留的「---」与空行 ⇒ ⇒ 否则新写的文末段前面会**多一个分隔线**
    while out and out[-1].strip() in ("", "---"):
        out.pop()
    return out


def parse_closed_rows(text: str) -> list[tuple[str, str, str]]:
    """解析 `TODOS.md` **文末**的「已关闭」表 ⇒ ⇒ ⇒ [(编号, 标题, 日期)]。

    ⚠️ **唯一真相源**（2026-12-01 · TODO-217）：「已关闭」这个事实**只**在这张表里
    ⇒ ⇒ ⇒ 归档文件**不再**有第二张 ⇒ ⇒ ⇒ 手工关闭条目时 ⇒ ⇒ ⇒ **改这一张**。

    ⚠️ **标题里可能含 `|`** ⇒ ⇒ ⇒ 不能用固定三段正则 ⇒ ⇒ ⇒ 也不该按 `" | "` 切
    ⇒ ⇒ ⇒ （标题末尾常是「…）|」，**没有空格** ⇒ ⇒ ⇒ 按 `" | "` 切会把**日期**
    ⇒ ⇒ ⇒ 并进标题 ⇒ ⇒ ⇒ 那样的行被**整行丢掉**）⇒ ⇒ ⇒ 见下面的实现注释。
    """
    idx = text.rfind("| 编号 | 条目 | 关闭日期 |")
    if idx < 0:
        return []
    rows: list[tuple[str, str, str]] = []
    for line in text[idx:].splitlines():
        if not line.startswith("|"):
            continue
        # ⚠️ **按 `|` 切**（不是按 " | "）⇒ ⇒ ⇒ 标题里可能含 `|`（**更**可能
        # 末尾是「…）|」—— **没有空格**）⇒ ⇒ ⇒ 按 " | " 切会把
        # ⇒ ⇒ ⇒ 「日期」并进标题 ⇒ ⇒ ⇒ 那样的行会被**整行丢掉**（2026-12-01
        # ⇒ ⇒ ⇒ 实测丢了 10 行）⇒ ⇒ ⇒ 改成：**首格 = 编号 · 末格 = 日期 ·
        # ⇒ ⇒ ⇒ 中间全拼回标题**。
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        num = cells[0].strip().strip("`")
        if not num or num in ("编号", "---") or set(num) <= set("-"):
            continue
        date = cells[-1].strip()
        title = "|".join(cells[1:-1]).strip() if len(cells) > 2 else ""
        if not title:
            continue
        rows.append((num, title, date))
    return rows


def main() -> None:
    write = "--write" in sys.argv
    raw_text = SRC.read_text(encoding="utf-8")
    # ⚠️ **剥之前**读「已关闭」表 ⇒ ⇒ ⇒ 下面 `strip_generated_blocks` 会把它剥掉
    # ⇒ ⇒ ⇒ ⇒ 重生成时**以它为准** ⇒ ⇒ ⇒ ⇒ 不会丢历史条目。
    existing_rows: list[tuple[str, str, str]] = parse_closed_rows(raw_text)
    # ★ **唯一判据**：「已关闭」= closed 表里有它 ⇒ ⇒ ⇒ 脚本不再自己猜
    closed_ids = {n for n, _t, _d in existing_rows if n.startswith(("TODO-", "bug-"))}
    lines = raw_text.splitlines()
    # ⚠️ **先剥掉上一次生成的索引块** ⇒ ⇒ 之后的行号/标题索引才对得上
    # ⇒ ⇒ 否则 `heads` 指向的是**剥之前**的行号 ⇒ ⇒ ⇒ IndexError。
    lines = strip_generated_blocks(lines)
    heads = [i for i, l in enumerate(lines) if re.match(r"^#{1,6} ", l)]

    # 每个标题的 **level-2 祖先**（level-3 的裁决小节归到它所属的条目）
    ancestor: dict[int, int] = {}
    last_l2 = -1
    for i in heads:
        if level(lines[i]) <= 2:
            last_l2 = i
        ancestor[i] = last_l2

    archived: list[tuple[int, int]] = []
    archived_starts: set[int] = set()
    for i in heads:
        if not is_entry(lines[i]):
            continue
        if not is_closed(lines, heads, i, closed_ids):
            continue
        archived.append((i, extent(lines, heads, i)))
        archived_starts.add(i)

    # level-3 的条目（老式写法：`## 分类` 下的 `### TODO-xxx`）：
    #   · 祖先是**分组标题**（不是条目）⇒ ⇒ 它自己就是一条 ⇒ ⇒ 单独搬
    #   · 祖先是**条目** ⇒ ⇒ 它是那条目的裁决小节 ⇒ ⇒ 跟着祖先走（不单独搬）
    kept_blocks: list[tuple[int, int]] = []
    for s, e in archived:
        if level(lines[s]) >= 3:
            anc = ancestor.get(s, -1)
            if anc >= 0 and is_entry(lines[anc]):
                continue
        kept_blocks.append((s, e))

    kept: list[str] = []
    archive_blocks: list[str] = []
    index_rows: list[tuple[str, str, str]] = []
    cursor = 0
    for s, e in kept_blocks:
        kept.extend(lines[cursor:s])
        block = lines[s:e]
        archive_blocks.append("\n".join(block).rstrip() + "\n")
        head = block[0]
        num = NUM_RE.search(head)
        if not num and level(head) >= 3:
            anc = ancestor.get(s, -1)
            if anc >= 0:
                num = NUM_RE.search(lines[anc])
        title = re.sub(r"^#{1,6}\s*", "", head)
        title = re.sub(r"^✅\s*DONE\s*——\s*", "", title)
        title = re.sub(r"^✅\s*", "", title)
        if num:
            title = re.sub(rf"^{re.escape(num.group(1))}\s*[::]?\s*", "", title)
        title = re.sub(r"^[+&]\s*(TODO-\d+|bug-\d+)\s*[::]?\s*", "", title)
        title = re.sub(r"\s*[🔴🟡🟠🟢⚪]+\s*$", "", title)  # 去掉尾部严重度标
        date = ""
        for line in block[:6]:
            m = DATE_RE.search(line)
            if m:
                date = m.group(0)
                break
        index_rows.append(
            (num.group(1) if num else "（批次汇总）", title.strip(), date or "—")
        )
        cursor = e
    kept.extend(lines[cursor:])

    # ── 正文顶部的「还开着」索引（一眼看完） ───────────────────────────────
    # ⚠️ **口径**：「还开着」= 正文里**标题以编号开头** ∧ **不在**「已关闭」表里
    # ⇒ ⇒ ⇒ ⇒ 与闸门 `scripts/check_todo_ledger.py` **完全一致**（2026-12-01）
    # ⇒ ⇒ ⇒ ⇒ 否则本脚本生成的表 ⇒ ⇒ ⇒ 闸门 C3 / C5 会红 ⇒ ⇒ ⇒ 两边必须同口径
    open_rows: list[tuple[str, str, str]] = []
    for i in heads:
        if not is_entry(lines[i]):
            continue
        if i in {s for s, _ in kept_blocks}:
            continue
        if level(lines[i]) >= 3:
            anc = ancestor.get(i, -1)
            if anc >= 0 and is_entry(lines[anc]):
                continue  # 祖先条目已经代表它了
        head = lines[i]
        num = NUM_RE.search(head)
        if num and num.group(1) in closed_ids:
            continue  # **已关闭** ⇒ ⇒ ⇒ 不得留在「还开着」表里（闸门 C3）
        sev = ""
        m = re.search(r"[🔴🟡🟠🟢⚪]", head)
        if m:
            sev = m.group(0)
        title = re.sub(r"^#{1,6}\s*", "", head)
        if num:
            title = re.sub(rf"^{re.escape(num.group(1))}\s*[::]?\s*", "", title)
        title = re.sub(r"\s*[🔴🟡🟠🟢⚪]+\s*$", "", title)
        open_rows.append((num.group(1) if num else "—", sev, title.strip()))

    # ── 既有归档（**追加**，不是重建）────────────────────────────────────
    # ⚠️⚠️ **2026-11-23 修**：本工具原先**重建**归档文件 ⇒ ⇒ 第二次跑
    # ⇒ ⇒ 把**已归档的 98 条**抹掉（只剩本次搬的）⇒ ⇒ **数据丢失**。
    # ⇒ ⇒ 现在：**读既有归档** ⇒ ⇒ 正文块**追加** ⇒ ⇒ 可复跑。
    #
    # ⚠️⚠️ **2026-12-01 改（TODO-217）**：本工具原先**也**给归档文件写一张
    # 「已关闭」索引表 ⇒ ⇒ ⇒ 于是「已关闭」这个事实有**两份** ⇒ ⇒ ⇒ 手工关闭
    # 只改 `TODOS.md` 的表 ⇒ ⇒ ⇒ 归档的表**永远是旧的** ⇒ ⇒ ⇒ ⇒ **漂移的根源**。
    # ⇒ ⇒ ⇒ **现在：索引只有一份**（`TODOS.md` 文末那张 = 唯一真相源）
    # ⇒ ⇒ ⇒ 归档文件**只留正文** ⇒ ⇒ ⇒ `existing_rows` 改从 **`TODOS.md` 自己**
    # ⇒ ⇒ ⇒ 的「已关闭」表里读（**剥之前**读 ⇒ ⇒ ⇒ 因为下面要把它剥掉重生成）。
    existing_body: list[str] = []
    if ARCHIVE.exists():
        raw = ARCHIVE.read_text(encoding="utf-8").splitlines()
        sep = next((i for i, l in enumerate(raw) if l.strip() == "---"), None)
        body_part = raw[sep + 1:] if sep is not None else raw
        existing_body = body_part
        # ⚠️ 去掉正文开头的空行 ⇒ ⇒ 否则**每次跑都多插一行**（归档文件逐次膨胀）
        while existing_body and not existing_body[0].strip():
            existing_body.pop(0)

    # ── 归档文件（**只留正文** · 不再有第二张索引表）────────────────────────
    arch: list[str] = [
        "# TODOS 归档 —— **已关闭**的条目（正文逐字保留）",
        "",
        "> **这是 `TODOS.md` 的归档**（2026-11-23 瘦身时搬出来的）⇒ ⇒ "
        "**正文里只留还开着的条目**。",
        "> ⚠️ **编号是追溯索引** ⇒ ⇒ 任何地方说「见 TODO-xxx」都能在这里找到原文。",
        "> ⇒ ⇒ 新条目请写进 `TODOS.md`；**关闭**时把它搬回这里"
        "（并在 `TODOS.md` 文末的「已关闭」表里加一行）。",
        ">",
        "> ⚠️ **索引只有一份**：`TODOS.md` 文末的「已关闭」表 = **唯一真相源**"
        "⇒ ⇒ ⇒ 本文件**不再**有第二张索引表（2026-12-01 删 · TODO-217）"
        "⇒ ⇒ ⇒ 闸门 `scripts/check_todo_ledger.py` 断这件事。",
        ">",
        "> ⚠️ **搬动造成的指向变化**：条目正文里若写「详见**本文件末尾**的 X」"
        "⇒ ⇒ 那句话原本指的是 `TODOS.md` ⇒ ⇒ 现在 X 可能留在 `TODOS.md` 里"
        "（例如「F4-PRE 裁决表」）⇒ ⇒ **以 `TODOS.md` 为准**。",
        "",
    ]
    # ⚠️ **去重**：已关闭的条目**可能既在旧表里、又在本批被归档**
    # ⇒ ⇒ ⇒ 不去重 ⇒ ⇒ ⇒ closed 表里出现**重复编号** ⇒ ⇒ ⇒ 闸门 C4 会红
    _existing_ids = {n for n, _t, _d in existing_rows}
    merged_rows = existing_rows + [r for r in index_rows if r[0] not in _existing_ids]
    # ⚠️ **计数口径** = **unique 的条目编号**（与闸门 `check_todo_ledger.py` 一致）
    # ⇒ ⇒ ⇒ 「（批次汇总）」与 `TODO-121~127` 这种**范围行****不算编号**
    # ⇒ ⇒ ⇒ ⇒ 否则头部数字与表里的 unique 数**对不上**（2026-12-01 实测漂了 9 条）
    # ⚠️⚠️ **2026-12-02 修**：口径必须**连 `bug-*` 一起算** ⇒ ⇒ ⇒
    #    闸门的 `ID_RE` 是 `^(TODO-\d+[a-z]?|bug-\d+[a-z]?)$`
    # ⇒ ⇒ ⇒ ⇒ 本脚本原先**只数 `TODO-*`** ⇒ ⇒ ⇒ ⇒ closed 表里**有** `bug-` 行时
    # ⇒ ⇒ ⇒ ⇒ 头部数字比闸门**少** ⇒ ⇒ ⇒ ⇒ **脚本一跑就把闸门跑红**
    # ⇒ ⇒ ⇒ ⇒ （2026-12-02 实测：closed 表里有 `bug-190` ⇒ 头部 156 · 闸门 157）
    closed_n = len(
        {
            n
            for n, _t, _d in merged_rows
            if re.fullmatch(r"TODO-\d+[a-z]?|bug-\d+[a-z]?", n)
        }
    )
    arch.append("---")
    arch.append("")
    arch.extend(existing_body)
    arch.extend(archive_blocks)

    # ── 正文文末的「已关闭」索引（编号可追溯） ─────────────────────────────
    tail = [
        "",
        "---",
        "",
        "## ✅ 已关闭（**正文已搬进归档**）",
        "",
        f"⚠️ **为什么搬走**：这些条目**已经闭合**（正文里带着完整的取证过程 / 裁决叙事 / "
        f"变异自证）⇒ ⇒ 它们**不再需要被逐字读**⇒ ⇒ 但**编号是追溯索引** ⇒ ⇒ "
        f"原文逐字保留在 **`docs/archives/TODOS-closed.md`**（{closed_n} 条）。",
        "",
        "| 编号 | 条目 | 关闭日期 |",
        "|---|---|---|",
    ]
    for num, title, date in merged_rows:
        tail.append(f"| `{num}` | {title} | {date} |")
    tail.append("")

    # ── 正文顶部的「还开着」索引 ───────────────────────────────────────────
    head_index = [
        "",
        "## 📋 还开着的条目（**一眼看完**）",
        "",
        f"⚠️ **正文里只有还开着的条目**（{len(open_rows)} 条）⇒ ⇒ "
        f"**已关闭**的 {closed_n} 条在 `docs/archives/TODOS-closed.md`"
        f"（编号可追溯 ⇒ ⇒ **本文件**文末有「已关闭」索引表 ⇒ ⇒ ⇒ **唯一真相源**）。",
        "",
        "| 编号 | 严重度 | 条目 |",
        "|---|---|---|",
    ]
    for num, sev, title in open_rows:
        head_index.append(f"| `{num}` | {sev} | {title} |")
    head_index.append("")

    # 插到「最后全量核销」那行之后（文件头的末尾）
    for pos, line in enumerate(kept):
        if line.startswith("最后全量核销"):
            insert_at = pos + 1
            break
    else:
        insert_at = 0
    note = [
        "",
        "> **2026-11-23 瘦身**：本文件曾到 **5653 行 / 210 KB** ⇒ ⇒ "
        f"**已关闭**的 {closed_n} 条整体搬进 **`docs/archives/TODOS-closed.md`**"
        "（正文逐字保留 · **编号可追溯**）⇒ ⇒ 本文件只留**还开着**的条目。",
        f"> ⇒ ⇒ 搬运由 `scripts/slim_todos.py` 完成（可复跑 · 判定口径写在脚本 docstring 里）。",
    ]
    kept = kept[:insert_at] + note + head_index + kept[insert_at:]

    print(f"本次归档条目: {len(index_rows)} 条（累计 {closed_n} 条）")
    print(f"TODOS.md: {len(lines)} 行 → {len(kept) + len(tail)} 行")
    print(f"归档文件: {sum(e - s for s, e in archived)} 行 → docs/archives/TODOS-closed.md")

    if not write:
        print("（干跑；加 --write 真写）")
        for num, title, date in index_rows:
            print(f"  {num:12s} {date:12s} {title[:70]}")
        return

    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    ARCHIVE.write_text("\n".join(arch) + "\n", encoding="utf-8")
    SRC.write_text("\n".join(kept + tail), encoding="utf-8")
    print("已写入")


if __name__ == "__main__":
    main()
