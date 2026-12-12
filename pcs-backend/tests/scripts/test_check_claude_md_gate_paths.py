"""`scripts/check_claude_md_gate_paths.py` 的守卫（TODO-285）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在**仓库根**（不在后端包里）⇒ ⇒ ⇒ 而本仓**只有后端这一套 pytest**
⇒ ⇒ ⇒ ⇒ 仓库根的脚本没有别的落点 ⇒ ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（先例：`test_check_docs_complete.py` 守仓库根的同名脚本）。

## 本文件钉的规则

1. **真 `CLAUDE.md` 里一条路径都不许指向不存在的文件** ⇒ ⇒ ⇒
   这正是 TODO-285 的**原始形状**（`pcs-backend/scripts/check_sast.py` 那种）。
2. ⚠️ **空跑 = 假绿** ⇒ ⇒ ⇒ 一条路径都抽不到 ⇒ ⇒ ⇒ **判失败**（不是「通过」）。
3. ⚠️ **两种路径口径都要认**（仓根相对 / `cd pcs-backend &&` 相对）
   ⇒ ⇒ ⇒ 否则守卫会把**正确的**写法判红 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 那就是「为了变绿而改坏」。

## 变异自证

见文件末尾 `test_mutation_*`：把守卫的判据改松 ⇒ 用例必须红。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "check_claude_md_gate_paths.py"
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_claude_md_gate_paths", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load_module()


@pytest.fixture
def fake_repo(tmp_path: Path) -> Path:
    """一棵**假的仓库树** ⇒ ⇒ ⇒ 用例不依赖真仓库布局。

    ⚠️ **布局刻意复刻真实那个 bug 的形状**：
    `check_sast.py` 只在**仓根** `scripts/`（不在 `pcs-backend/scripts/`）
    ⇒ ⇒ ⇒ 于是「写 `pcs-backend/scripts/check_sast.py`」就是**错的写法**。
    """
    (tmp_path / "scripts").mkdir()
    (tmp_path / "pcs-backend" / "scripts").mkdir(parents=True)
    (tmp_path / "pcs-backend" / "app" / "services").mkdir(parents=True)
    root_sh = tmp_path / "scripts" / "check_docs_complete.sh"
    root_sh.write_text("#!/bin/sh\n", encoding="utf-8")
    root_py = tmp_path / "scripts" / "check_sast.py"
    root_py.write_text("#\n", encoding="utf-8")
    backend_sh = tmp_path / "pcs-backend" / "scripts" / "pytest_pg.sh"
    backend_sh.write_text("#!/bin/sh\n", encoding="utf-8")
    backend_py = tmp_path / "pcs-backend" / "app" / "services" / "calc_lineage.py"
    backend_py.write_text("#\n", encoding="utf-8")
    return tmp_path


# === 真仓库 ===


def test_the_real_claude_md_has_only_existing_paths() -> None:
    """⚠️ **真 `CLAUDE.md`** ⇒ 一条路径都不许指向不存在的文件。

    ⇒ 这条用例就是 TODO-285 的**原始形状**的守卫：
    `pcs-backend/scripts/check_sast.py`（实际只在**仓根** `scripts/`）
    ⇒ ⇒ ⇒ 一旦写回去 ⇒ ⇒ ⇒ 这条用例立刻红。
    """
    text = CLAUDE_MD.read_text(encoding="utf-8")
    problems = mod.check_text(text, REPO_ROOT)
    assert problems == [], problems


def test_the_real_guard_exits_zero() -> None:
    """跑真守卫 ⇒ 退出码 0（闸门本身不许是坏的）。"""
    assert mod.main([]) == 0


def test_the_guard_is_wired_into_the_docs_gate() -> None:
    """守卫必须挂在**批末闸门**里 ⇒ ⇒ ⇒ 否则它只是一段没人跑的代码。"""
    gate = (REPO_ROOT / "scripts" / "check_docs_complete.sh").read_text(encoding="utf-8")
    assert "check_claude_md_gate_paths.py" in gate


# === 判据的形状 ===


def test_a_bogus_path_is_reported(fake_repo: Path) -> None:
    """指向不存在文件的路径 ⇒ 判失败。"""
    text = "跑 `pcs-backend/scripts/check_sast.py`\n"
    problems = mod.check_text(text, fake_repo)
    assert problems, "不存在的路径居然没被判红"
    assert "check_sast.py" in problems[0]


def test_both_path_conventions_are_accepted(fake_repo: Path) -> None:
    """⚠️ **两种口径都要认** ⇒ ⇒ ⇒ 否则守卫会把**正确的**写法判红。

    ① 仓根相对：`scripts/check_docs_complete.sh`
    ② 后端相对：`cd pcs-backend && bash scripts/pytest_pg.sh`
    """
    text = (
        "`scripts/check_docs_complete.sh`\n"
        "`cd pcs-backend && bash scripts/pytest_pg.sh`\n"
    )
    assert mod.check_text(text, fake_repo) == []


def test_bare_filename_is_resolved(fake_repo: Path) -> None:
    """裸文件名（`check_sast.py`）⇒ ⇒ ⇒ 在受控目录里找得到 ⇒ 判过。"""
    assert mod.check_text("跑 `check_sast.py`\n", fake_repo) == []


def test_empty_document_is_a_failure(fake_repo: Path) -> None:
    """⚠️ **空跑 = 假绿** ⇒ ⇒ ⇒ 一条路径都抽不到 ⇒ ⇒ ⇒ **判失败**。"""
    problems = mod.check_text("这里没有任何脚本路径。\n", fake_repo)
    assert problems, "空文档居然判过了 ⇒ ⇒ ⇒ 闸门空跑 = 假绿"


def test_line_numbers_are_reported(fake_repo: Path) -> None:
    """问题里要带**行号** ⇒ ⇒ ⇒ 否则人得自己数行。"""
    text = "第一行\n第二行 `scripts/nope.py`\n"
    problems = mod.check_text(text, fake_repo)
    assert problems
    assert "2" in problems[0]


def test_the_shipped_script_itself_is_referenced_in_claude_md() -> None:
    """守卫脚本自己也得在闸门清单里（否则没人知道它存在）。"""
    text = CLAUDE_MD.read_text(encoding="utf-8")
    assert "check_claude_md_gate_paths.py" in text


# === 变异自证 ===


def test_mutation_loosening_the_criterion_makes_the_bogus_case_pass(
    fake_repo: Path, monkeypatch
) -> None:
    """⚠️ **变异自证**：把「必须解析到真实文件」改松 ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明 `test_a_bogus_path_is_reported` **真的在管**（不是「反正绿的」）。
    """
    monkeypatch.setattr(mod, "resolve", lambda token, repo_root: Path("/nope/exists"))
    text = "跑 `pcs-backend/scripts/check_sast.py`\n"
    problems = mod.check_text(text, fake_repo)
    assert not problems, "守卫被改松了 ⇒ 那条用例必须红"


def test_mutation_emptying_the_extraction_makes_the_empty_case_pass(
    fake_repo: Path,
) -> None:
    """⚠️ **变异自证**：把「空跑判失败」改松 ⇒ ⇒ ⇒ 空跑用例必须红。

    ⇒ ⇒ ⇒ 证明「空跑 = 假绿」这条判据 **真的在管**。
    """
    problems = mod.check_text("这里没有任何脚本路径。\n", fake_repo, allow_empty=True)
    assert not problems, "空跑被改判通过了 ⇒ 那条用例必须红"
