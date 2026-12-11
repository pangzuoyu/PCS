"""SIM 导入 spec 的**附录 A 列名** ↔ **§2.2 模板格式**（TODO-241）。

## 为什么要有这条

`spec/PCS-SPEC-P3-SIM SIM 模块 输入.md` 此前**自相矛盾**：

- **§2.2**（模板格式）写 `Temp (°C)` / `Component Name`
  ⇒ ⇒ ⇒ 与**模板生成器实际发的表头**一致（`import_service.py::_STREAM_COLUMNS` /
  `_COMPONENT_COLUMNS`）⇒ ⇒ ⇒ 与 **parser** 实现一致（`excel_parser.py`）；
- **附录 A**（字段清单）写 `Temperature (°C)` ⇒ ⇒ ⇒ **另一套口径**
  ⇒ ⇒ ⇒ 按附录 A 造表的人**踩坑**。

⇒ ⇒ ⇒ 当时靠**别名表**让两种写法都能导（运行时不再炸）⇒ ⇒ ⇒ 但**spec 仍自相矛盾**
⇒ ⇒ ⇒ 下一个人照附录 A 改 parser ⇒ 又炸。

⇒ ⇒ ⇒ 修订后（V1.3.1）两份口径**必须一致** ⇒ ⇒ ⇒ 本测试逐条比对
⇒ ⇒ ⇒ 任何人再把附录 A 改成另一套 ⇒ ⇒ ⇒ **即红**。

## ⚠️ 跨包耦合 ⇒ **skipif**（不是失败）—— 但**只**在「spec 目录整个不在」时

后端-only 的检出（只 clone 了 `pcs-backend/`）里没有 `spec/`
⇒ ⇒ ⇒ 那种检出应当**跳过**，而不是**失败**（否则后端单独跑测试永远是红的）。

⚠️ **但跳过条件只能是「spec 目录整个不在」** ⇒ ⇒ ⇒ **文件不在 ⇒ 失败**
（否则守卫会在无人察觉的情况下消失 —— 与 `test_frontend_state_machine_seed.py` 同形）。
"""

from __future__ import annotations

from pathlib import Path

import pytest

#: 仓库根 = 本文件的上三级（tests/architecture/ → tests/ → pcs-backend/ → 根）
_REPO_ROOT = Path(__file__).resolve().parents[3]
#: spec 目录（相对仓库根）
_SPEC_DIR = _REPO_ROOT / "spec"
#: 本条要守的 spec 文件（**相对**路径 ⇒ 不写死绝对路径）
_SPEC_REL = Path("spec") / "PCS-SPEC-P3-SIM SIM 模块 输入.md"

pytestmark = pytest.mark.skipif(
    not _SPEC_DIR.is_dir(),
    reason="spec 目录不在本次检出里（后端-only 检出 ⇒ 跳过，不是失败）",
)


def _spec_text() -> str:
    """spec 正文（**存在性是守卫的一部分** ⇒ 缺文件 ⇒ 失败，不是跳过）。"""
    path = _REPO_ROOT / _SPEC_REL
    assert path.is_file(), (
        f"SIM 输入 spec 不见了：{_SPEC_REL} —— "
        "⚠️ 守卫会**整模块跳过**（exit 0）⇒ 附录 A 与 §2.2 的列名漂移"
        "从此没人抓 ⇒ 恢复这个文件，或同步删掉这条守卫。"
    )
    return path.read_text(encoding="utf-8")


def _first_tab_line_after(text: str, anchor: str, start: int) -> list[str]:
    """锚点之后**第一行制表符分隔**的行 ⇒ 列名列表。

    ⚠️ 锚点与表头之间**可能隔着散文行**（§2.2 的「双 Sheet 结构：」）
    ⇒ ⇒ ⇒ 所以按「**含制表符**」找，而不是「第一行非空」。
    """
    tail = text[start:]
    off = tail.index(anchor) + len(anchor)
    for line in tail[off:].splitlines():
        if "\t" in line and line.strip():
            return [c.strip() for c in line.split("\t") if c.strip()]
    raise AssertionError(f"锚点 {anchor!r} 之后没有制表符表头行")


def _appendix_columns(text: str, sheet_anchor: str) -> list[str]:
    """附录 A 里那张「列名 / 必填 / 类型」表的**列名**列表。

    ⚠️ 附录 A 的表也是**制表符分隔**（不是 markdown 管道表）
    ⇒ ⇒ ⇒ 先找到表头行「列名 / 必填 / 类型」，再收随后的制表符行。
    """
    tail = text[text.index(sheet_anchor):]
    rows: list[str] = []
    started = False
    for line in tail.splitlines():
        if "\t" not in line or not line.strip():
            if rows:
                break  # 表结束（下一段非表格行）
            continue
        cells = [c.strip() for c in line.split("\t") if c.strip()]
        if cells[0] == "列名":
            started = True
            continue
        if started:
            rows.append(cells[0])
    return rows


def test_appendix_a_sheet1_columns_match_section_2_2() -> None:
    """附录 A 的 **Sheet 1** 列名 == §2.2 的 Sheet 1 列名（逐条）。"""
    text = _spec_text()
    # §2.2（模板格式）—— 取**第一次**出现的 `Sheet 1: 物流列表`
    s22 = _first_tab_line_after(text, "Sheet 1: 物流列表", text.index("2.2 Excel 模板格式"))
    # 附录 A —— 取**最后一次**出现的标题（前面那处在目录里）
    appendix = text[text.rindex("附录 A：Excel 模板格式"):]
    a1 = _appendix_columns(appendix, "Sheet 1: 物流列表")

    assert a1 == s22, (
        "附录 A 的 Sheet 1 列名与 §2.2 不一致：\n"
        f"  §2.2      = {s22}\n"
        f"  附录 A    = {a1}\n"
        "⇒ ⇒ ⇒ 两者必须逐条相同（**以 §2.2 为准** —— 与模板生成器 / parser 一致）"
        "⇒ ⇒ ⇒ 不一致时按附录 A 造表的人会踩坑（TODO-241 的原症状）。"
    )


def test_appendix_a_sheet2_columns_match_section_2_2() -> None:
    """附录 A 的 **Sheet 2** 列名 == §2.2 的 Sheet 2 列名（逐条）。"""
    text = _spec_text()
    s22 = _first_tab_line_after(text, "Sheet 2: 组分组成", text.index("2.2 Excel 模板格式"))
    appendix = text[text.rindex("附录 A：Excel 模板格式"):]
    a2 = _appendix_columns(appendix, "Sheet 2: 组分组成")

    assert a2 == s22, (
        "附录 A 的 Sheet 2 列名与 §2.2 不一致：\n"
        f"  §2.2      = {s22}\n"
        f"  附录 A    = {a2}\n"
        "⇒ ⇒ ⇒ 两者必须逐条相同（**以 §2.2 为准**）"
    )


def test_appendix_a_documents_the_historical_column_aliases() -> None:
    """历史写法**必须留在附录 A 的说明里**（兼容 ⇒ 别让人以为旧文件坏了）。"""
    text = _spec_text()
    appendix = text[text.rindex("附录 A：Excel 模板格式"):]

    for alias in ("Temperature (°C)", "Component Name (alias ok)"):
        assert alias in appendix, (
            f"附录 A 里没有「{alias}」的兼容说明 ⇒ ⇒ ⇒ "
            "存量文件里用旧表头的人会以为模板坏了 ⇒ ⇒ ⇒ 补一条别名说明。"
        )
