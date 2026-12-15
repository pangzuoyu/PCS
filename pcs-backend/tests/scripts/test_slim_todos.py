"""`scripts/slim_todos.py` 的守卫（2026-12-15 · 批 B 台账更新时踩到）。

## 为什么有这个文件

`TODOS.md` 的顶部有一张**工具生成的**「还开着的条目」索引表 ⇒ ⇒ ⇒ 下次跑
`scripts/slim_todos.py` 时它必须被**剥掉再重生成**（否则文件里会出现两份）。

⚠️⚠️ **但剥的范围不能太大**：旧实现是「从 `## 📋 还开着的条目` 一路跳到
下一个 `#` 开头的行」⇒ ⇒ ⇒ ⇒ **表格后面、下一个标题之前**的**手写段落**
（譬如「本轮进展摘要」）会被**一起删掉** ⇒ ⇒ ⇒ ⇒ **静默丢内容**
（2026-12-15 实测：批 B 的进展摘要段落被 `slim_todos.py --write` 删了，
而脚本**没报任何错** ⇒ ⇒ ⇒ 闸门也照样绿）。

⇒ ⇒ ⇒ 本文件钉两件事：
1. **工具生成的那两块**（瘦身提示行 + 索引标题/说明/表格）**必须被剥掉**
   （否则脚本不幂等 ⇒ 第二次跑就多插一份）；
2. **手写内容必须活下来**（表格后面、下一个标题之前的段落）。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "slim_todos.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("slim_todos", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load_module()

#: 一份**最小可辨**的台账：工具生成的两块 + 一段手写内容。
SAMPLE = [
    "# TODOS.md — 样例",
    "",
    "最后全量核销：2026-10-06。",
    "",
    "> **2026-11-23 瘦身**：本文件曾到 5653 行。",
    "> ⇒ ⇒ 搬运由 `scripts/slim_todos.py` 完成（可复跑）。",
    "",
    "## 📋 还开着的条目（**一眼看完**）",
    "",
    "⚠️ **正文里只有还开着的条目**（2 条）⇒ ⇒ **已关闭**的 1 条在归档里。",
    "",
    "| 编号 | 严重度 | 条目 |",
    "|---|---|---|",
    "| `TODO-001` | 🟡 | 甲 |",
    "| `TODO-002` | 🟢 | 乙 |",
    "",
    "> ⚠️ **手写摘要段落**（本轮进展 · 必须活下来）。",
    "",
    "## 🔴 P0 — 真问题",
    "",
    "正文。",
]


def test_手写段落不被剥掉():
    """⚠️ **表格之后、下一个标题之前的段落必须活下来**（静默丢内容 = 事故）。"""
    out = mod.strip_generated_blocks(list(SAMPLE))

    assert any("手写摘要段落" in line for line in out), (
        "手写段落被 `slim_todos.py` 删掉了 ⇒ ⇒ ⇒ 静默丢内容 ⇒ ⇒ ⇒ "
        "剥的范围必须止于「工具生成的那几行」"
    )


def test_工具生成的索引块被剥掉():
    """旧索引（标题 + 说明 + 表格）**必须**被剥掉 ⇒ ⇒ ⇒ 否则脚本不幂等。"""
    out = mod.strip_generated_blocks(list(SAMPLE))
    text = "\n".join(out)

    assert "## 📋 还开着的条目" not in text
    assert "⚠️ **正文里只有还开着的条目**" not in text
    assert "| `TODO-001` | 🟡 | 甲 |" not in text


def test_瘦身提示行被剥掉():
    """工具自己写的瘦身提示行**必须**被剥掉 ⇒ ⇒ ⇒ 否则每次跑多插一份。"""
    out = mod.strip_generated_blocks(list(SAMPLE))

    assert not any(line.startswith("> **2026-11-23 瘦身**") for line in out)
    assert not any(line.startswith("> ⇒ ⇒ 搬运由") for line in out)


def test_普通正文与标题原样保留():
    """剥的范围**只**限工具生成的那几行 ⇒ ⇒ ⇒ 其余内容一字不动。"""
    out = mod.strip_generated_blocks(list(SAMPLE))

    assert "## 🔴 P0 — 真问题" in out
    assert "# TODOS.md — 样例" in out
    assert "最后全量核销：2026-10-06。" in out
