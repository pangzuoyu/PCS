---
module: pcs-backend (ruff / E501 批量清理)
date: 2026-12-06
problem_type: workflow_pattern
component: tooling
severity: low
symptoms:
  - "「这行只有 60 个字符，ruff 为什么说超长？」⇒ ⇒ 因为它按**显示宽度**算"
  - "`len(line)` / `awk '{print length($0)}'` 都给出「不超长」的结论 ⇒ ⇒ 两个都骗人"
  - "docstring 里的 Markdown 表格行改不动 ⇒ ⇒ 因为表格**没法折行**"
root_cause: e501_counts_display_columns_not_characters
resolution_type: tooling_fix
framework_version: ruff 0.x (line-length = 100)
related_components:
  - tooling
  - testing_framework
tags:
  - ruff
  - e501
  - cjk
  - line-length
---

# ruff E501 按**显示宽度**算，不按字符数

## 事实

ruff 的 E501 用的是**显示宽度**（Unicode East Asian Width）
⇒ ⇒ **CJK 字符算 2 列**，全角标点也算 2 列
⇒ ⇒ ⇒ 一行 50 个汉字 = 100 列 = **正好到线**。

⇒ ⇒ ⇒ `len(line)`（Python 字符数）**永远偏低**
⇒ ⇒ ⇒ `awk '{print length($0)}'` 更低（按**字节**数，中文 3 字节）
⇒ ⇒ ⇒ **两个都不能用来判断 E501**。

## 正确判断方式

```bash
uv run ruff check app tests            # 唯一权威
```

或自己算宽度（Python 侧）：

```python
import unicodedata
def width(s: str) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in s)
```

## 清理 E501 的实战注意

1. **docstring 里的 Markdown 表格改不动** ⇒ ⇒ 表格行**没法折行**
   ⇒ ⇒ ⇒ 唯一出路：**改成 bullet 列表**（本批统一策略）。
2. **`replace_all` 删多了，linter 会喊**：`replace_all=True` 是**字符串级**的
   ⇒ ⇒ ⇒ 一个长行拆成两行后，两行都成了同一个短串 ⇒ ⇒ ⇒ 第二次替换把两行都改了
   ⇒ ⇒ ⇒ 用**唯一上下文**做锚（把整段一起替换），别用短串 + `replace_all`。
3. **正则插 import 会插进多行块** ⇒ ⇒ ⇒ 自动插 `import` 时要确保落点是
   **单行块**的开头（`^from ... import` 顶格），否则会插到 `(` 后面。

## 关联

- `.wolf/cerebrum.md` E 段「**显示宽度** / E501 / **表格不能折行**」
