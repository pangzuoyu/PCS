"""`scripts/check_claude_md_gate_semantics.py` 的守卫（bug-2363）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在**仓库根**（不在后端包里）⇒ ⇒ ⇒ 而本仓**只有后端这一套 pytest**
⇒ ⇒ ⇒ ⇒ 仓库根的脚本没有别的落点 ⇒ ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（先例：`test_check_claude_md_gate_paths.py` 守仓库根的同名脚本）。

## 本文件钉的规则

1. **文档里关于脚本的说法必须与脚本源码一致** ⇒ ⇒ ⇒ 这正是 bug-2363 的形状
   （说「退出码恒 0」而源码里是 `return 1` ⇒ ⇒ ⇒ ⇒ 教人忽略真判据）。
2. **脚本退不出非零时，文档必须说「退出码不可信」** ⇒ ⇒ ⇒ 否则「exit 0 = 通过」= 假绿。
3. **脚本需要后端 venv 时，文档必须给出后端 venv 的跑法**
   ⇒ ⇒ ⇒ 否则照抄 ⇒ `ModuleNotFoundError` ⇒ ⇒ ⇒ 闸门根本没启动。
4. ⚠️ **空跑 = 假绿** ⇒ ⇒ ⇒ 一条闸门脚本都解析不到 ⇒ ⇒ ⇒ **判失败**。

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
SCRIPT = REPO_ROOT / "scripts" / "check_claude_md_gate_semantics.py"
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_claude_md_gate_semantics", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load_module()


@pytest.fixture
def fake_repo(tmp_path: Path) -> Path:
    """一棵**假的仓库树** ⇒ ⇒ ⇒ 用例不依赖真仓库布局。

    ⚠️ 三个脚本**刻意复刻三种形状**：
    ① `payload.py` —— `return 1`（退出码是判据）+ `import app`（要后端 venv）；
    ② `always_zero.py` —— 退出码恒 0（**判据形态与①相反**）；
    ③ `plain.sh` —— `set -e` ⇒ 退出码也是判据（防「shell 一律不可信」）。
    """
    (tmp_path / "scripts").mkdir()
    (tmp_path / "pcs-backend" / "scripts").mkdir(parents=True)
    (tmp_path / "pcs-backend" / "app").mkdir()
    (tmp_path / "scripts" / "plain.sh").write_text(
        "#!/bin/sh\nset -euo pipefail\necho hi\n", encoding="utf-8"
    )
    (tmp_path / "pcs-backend" / "scripts" / "payload.py").write_text(
        "def main() -> int:\n"
        "    from app.main import app  # noqa: F401\n"
        "    return 1\n"
        "\n"
        "if __name__ == '__main__':\n"
        "    import sys\n"
        "    sys.exit(main())\n",
        encoding="utf-8",
    )
    (tmp_path / "pcs-backend" / "scripts" / "always_zero.py").write_text(
        "def main() -> int:\n    print('all good')\n    return 0\n", encoding="utf-8"
    )
    return tmp_path


# === 真仓库 ===


def test_the_real_claude_md_agrees_with_the_scripts() -> None:
    """⚠️ **真 `CLAUDE.md`** ⇒ ⇒ ⇒ 关于脚本的说法不许与源码对不上。

    ⇒ 这条用例就是 bug-2363 的**原始形状**的守卫：
    一旦把「退出码恒 0」写回去 ⇒ ⇒ ⇒ 这条用例立刻红。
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
    assert "check_claude_md_gate_semantics.py" in gate


def test_the_shipped_guard_is_referenced_in_claude_md() -> None:
    """守卫脚本自己也得在闸门清单里（否则没人知道它存在）。"""
    text = CLAUDE_MD.read_text(encoding="utf-8")
    assert "check_claude_md_gate_semantics.py" in text


# === R1a · 退出码形态 ===


def test_a_false_disclaimer_is_reported(fake_repo: Path) -> None:
    """⚠️ **今天的形状**：脚本有 `return 1` ⇒ ⇒ ⇒ 文档却说「退出码恒 0」⇒ ⇒ ⇒ 判红。"""
    text = (
        "跑 `cd pcs-backend && uv run python scripts/payload.py`"
        "（退出码恒 0 ⇒ 别拿退出码判它成功）\n"
    )
    problems = mod.check_text(text, fake_repo)
    assert problems, "错误的免责标注居然没被判红"
    assert "payload.py" in problems[0]


def test_markdown_bold_does_not_hide_the_disclaimer(fake_repo: Path) -> None:
    """⚠️ **粗体不许把守卫骗过去** ⇒ ⇒ ⇒ `**退出码恒 0**` 也得咬住。"""
    text = "跑 `cd pcs-backend && uv run python scripts/payload.py`（**退出码恒 0**）\n"
    problems = mod.check_text(text, fake_repo)
    assert problems, "粗体把免责标注藏起来了 ⇒ ⇒ ⇒ 守卫被骗了"


def test_a_true_exit_code_claim_is_accepted(fake_repo: Path) -> None:
    """脚本退出码**是**判据 ⇒ ⇒ ⇒ 文档不写免责 ⇒ ⇒ ⇒ 判过（别把对的判红）。"""
    text = "跑 `cd pcs-backend && uv run python scripts/payload.py`（退出码是判据）\n"
    assert mod.check_text(text, fake_repo) == []


def test_a_script_that_cannot_fail_must_be_disclaimed(fake_repo: Path) -> None:
    """⚠️ 脚本**退不出非零** ⇒ ⇒ ⇒ 文档必须说「退出码不可信」⇒ ⇒ ⇒ 否则判红。

    ⇒ ⇒ ⇒ 否则「exit 0 = 通过」= 假绿。
    """
    text = "跑 `cd pcs-backend && uv run python scripts/always_zero.py`（RC 0 即通过）\n"
    problems = mod.check_text(text, fake_repo)
    assert problems, "退不出非零的脚本被当成能判失败 ⇒ ⇒ ⇒ 守卫漏了"
    assert "always_zero.py" in problems[0]


def test_a_disclaimer_for_a_script_that_cannot_fail_is_accepted(fake_repo: Path) -> None:
    """退不出非零 + 文档**已**免责 ⇒ ⇒ ⇒ 判过。"""
    text = (
        "跑 `cd pcs-backend && uv run python scripts/always_zero.py`"
        "（退出码不可信 ⇒ 逐条读输出）\n"
    )
    assert mod.check_text(text, fake_repo) == []


def test_a_shell_script_with_set_e_is_trustworthy(fake_repo: Path) -> None:
    """⚠️ shell 脚本**有** `set -e` ⇒ ⇒ ⇒ 退出码也是判据 ⇒ ⇒ ⇒ 免责标注 ⇒ ⇒ ⇒ 判红。"""
    text = "跑 `bash scripts/plain.sh`（退出码恒 0 ⇒ 逐条读输出）\n"
    problems = mod.check_text(text, fake_repo)
    assert problems, "`set -e` 的脚本被当成不可信 ⇒ ⇒ ⇒ 守卫误判"


# === R2 · 运行环境 ===


def test_a_backend_venv_script_needs_a_backend_venv_invocation(fake_repo: Path) -> None:
    """⚠️ 脚本 `import app` ⇒ ⇒ ⇒ 必须用后端 venv 的解释器 ⇒ ⇒ ⇒ 没给跑法 ⇒ ⇒ ⇒ 判红。

    ⇒ ⇒ ⇒ 否则照抄 ⇒ `ModuleNotFoundError` ⇒ ⇒ ⇒ 闸门根本没启动 ⇒ ⇒ ⇒ 假绿。
    """
    text = "跑 `python3 scripts/payload.py`\n"
    problems = mod.check_text(text, fake_repo)
    assert problems, "没给后端 venv 跑法居然判过了"
    assert "payload.py" in problems[0]


def test_a_backend_venv_script_is_accepted_with_cd_pcs_backend(fake_repo: Path) -> None:
    """给了 `cd pcs-backend` ⇒ ⇒ ⇒ 判过（别把对的判红）。"""
    text = "跑 `cd pcs-backend && uv run python scripts/payload.py`\n"
    assert mod.check_text(text, fake_repo) == []


def test_a_backend_venv_script_is_accepted_with_explicit_project(fake_repo: Path) -> None:
    """`--project pcs-backend` 也是合法跑法 ⇒ ⇒ ⇒ 判过。"""
    text = "跑 `uv run --project pcs-backend python scripts/payload.py`\n"
    assert mod.check_text(text, fake_repo) == []


def test_a_plain_script_needs_no_backend_venv(fake_repo: Path) -> None:
    """不需要后端 venv 的脚本 ⇒ ⇒ ⇒ 别硬要求它 `cd pcs-backend`。"""
    text = "跑 `bash scripts/plain.sh`\n"
    assert mod.check_text(text, fake_repo) == []


# === 判据的形状 ===


def test_empty_document_is_a_failure(fake_repo: Path) -> None:
    """⚠️ **空跑 = 假绿** ⇒ ⇒ ⇒ 一条闸门脚本都抽不到 ⇒ ⇒ ⇒ **判失败**。"""
    problems = mod.check_text("这里没有任何脚本路径。\n", fake_repo)
    assert problems, "空文档居然判过了 ⇒ ⇒ ⇒ 闸门空跑 = 假绿"


def test_line_numbers_are_reported(fake_repo: Path) -> None:
    """问题里要带**行号** ⇒ ⇒ ⇒ 否则人得自己数行。"""
    text = "第一行\n第二行 跑 `cd pcs-backend && uv run python scripts/payload.py`（退出码恒 0）\n"
    problems = mod.check_text(text, fake_repo)
    assert problems
    assert "2" in problems[0]


def test_non_script_references_are_ignored(fake_repo: Path) -> None:
    """非闸门脚本的引用（`app/` · `tests/` 下的模块）⇒ ⇒ ⇒ 不归本守卫管。

    ⚠️ 文档里**必须**至少有一条闸门脚本引用 ⇒ ⇒ ⇒ 否则就是「空跑 = 假绿」（另有用例）。
    """
    text = (
        "见 `app/services/calc_lineage.py` 的 docstring\n"
        "跑 `bash scripts/plain.sh`\n"
    )
    assert mod.check_text(text, fake_repo) == []


# === 变异自证 ===


def test_mutation_claiming_every_script_is_trustworthy(fake_repo: Path, monkeypatch) -> None:
    """⚠️ **变异自证**：把「退出码是不是判据」一律判成可信 ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明「退不出非零」那条判据 **真的在管**。
    """
    original = mod.derive_facts

    def _mutated(path: Path):
        facts = original(path)
        return mod.ScriptFacts(facts.path, True, facts.needs_backend_venv)

    monkeypatch.setattr(mod, "derive_facts", _mutated)
    text = "跑 `cd pcs-backend && uv run python scripts/always_zero.py`（RC 0 即通过）\n"
    problems = mod.check_text(text, fake_repo)
    assert not problems, "守卫被改松了 ⇒ 那条用例必须红"


def test_mutation_blinding_the_disclaimer_pattern(fake_repo: Path, monkeypatch) -> None:
    """⚠️ **变异自证**：把免责措辞的匹配改成永不命中 ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明「文档说了错话要判红」这条判据 **真的在管**。
    """
    import re

    monkeypatch.setattr(mod, "_DISCLAIMER_RE", re.compile(r"(?!x)x"))
    text = (
        "跑 `cd pcs-backend && uv run python scripts/payload.py`"
        "（退出码恒 0 ⇒ 别拿退出码判它成功）\n"
    )
    problems = mod.check_text(text, fake_repo)
    assert not problems, "免责措辞匹配被改瞎了 ⇒ 那条用例必须红"


def test_mutation_blinding_the_backend_venv_fact(fake_repo: Path, monkeypatch) -> None:
    """⚠️ **变异自证**：把「要不要后端 venv」一律判成不要 ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明「运行环境」这条判据 **真的在管**。
    """
    original = mod.derive_facts

    def _mutated(path: Path):
        facts = original(path)
        return mod.ScriptFacts(facts.path, facts.has_nonzero_exit, False)

    monkeypatch.setattr(mod, "derive_facts", _mutated)
    text = "跑 `python3 scripts/payload.py`\n"
    problems = mod.check_text(text, fake_repo)
    assert not problems, "后端 venv 判据被改瞎了 ⇒ 那条用例必须红"
